# ADR 0016 — Inventory Structure Model and Deactivation Semantics

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owner:** Backend Team
- **Scope:** Inventory persistence (`app.inventory`): warehouses, product categories, lifecycle
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/213
- **Supersedes:** —

---

## 1. Context

Issue #214 introduced the first inventory persistence entities: `Warehouse` and
`ProductCategory`. Future `Part` records and inbound/outbound stock documents will reference these
rows. Historical documents must remain readable after a warehouse or category is retired, while
active pickers and operational commands must not offer retired rows.

The model therefore needs explicit choices for warehouse manager ownership, multi-level category
storage, duplicate-name rules, and the meaning of deletion versus deactivation. This ADR records
those choices and sets the referential-integrity contract for future inventory models.

## 2. Decision Drivers

| # | Driver | Weight | Why it matters |
| --- | --- | --- | --- |
| D1 | Historical record integrity | 5 | Old stock documents must keep valid master-data references. |
| D2 | Referential integrity | 5 | Invalid managers, parents, or master references must be rejected. |
| D3 | Query and traversal simplicity | 4 | Active warehouse lists and category trees need predictable queries. |
| D4 | Lifecycle visibility | 4 | Retired rows must disappear from active flows but remain auditable. |
| D5 | Implementation and maintenance cost | 3 | Must fit the existing Django/DRF stack without heavy machinery. |

## 3. Options Considered

### Option A — Hard-delete master data with nullable snapshots

- **Strengths:** Small tables; no lifecycle flag; simple delete operations.
- **Weaknesses:** Deleting a manager or category breaks or nulls historical links; snapshots
  duplicate labels and can drift from the live master record.
- **Official documentation:** <https://docs.djangoproject.com/en/5.2/ref/models/fields/>

### Option B — Protected relational structure with soft deactivation

- **Strengths:** `PROTECT` blocks destructive deletes, `is_active` hides retired rows from active
  flows, and a self-referencing parent FK models multi-level categories with simple queries.
- **Weaknesses:** Retired rows stay in tables; cycle checks need application validation; every
  read path must choose whether to filter inactive rows.
- **Official documentation:** <https://docs.djangoproject.com/en/5.2/ref/models/fields/>

### Option C — Separate archive tables with periodic row moves

- **Strengths:** Live tables stay small; archived rows keep full copies of retired records.
- **Weaknesses:** Moving rows complicates foreign keys, transactions, and historical joins;
  references to moved rows must be rewritten or resolved through a second lookup path.
- **Official documentation:** <https://docs.djangoproject.com/en/5.2/topics/db/transactions/>

## 4. Comparison

| Criterion | Weight | A | B | C |
| --- | --- | --- | --- | --- |
| Historical record integrity (D1) | 5 | 2 | 5 | 4 |
| Referential integrity (D2) | 5 | 2 | 5 | 4 |
| Query and traversal simplicity (D3) | 4 | 4 | 4 | 2 |
| Lifecycle visibility (D4) | 4 | 1 | 5 | 3 |
| Implementation and maintenance cost (D5) | 3 | 5 | 4 | 1 |
| **Weighted total** | | **55** | **98** | **63** |

Weighted totals: A = 10 + 10 + 16 + 4 + 15 = 55; B = 25 + 25 + 16 + 20 + 12 = 98;
C = 20 + 20 + 8 + 12 + 3 = 63. Scores are 1 (poor) to 5 (excellent), multiplied by weight.

## 5. Decision

Adopt Option B: a normalized relational model with protected references and explicit soft
deactivation.

1. **Warehouse fields.** `name` (`CharField(max_length=255)`, required); `address` (`TextField`,
   required); `manager` (non-null FK to `settings.AUTH_USER_MODEL`, `on_delete=PROTECT`,
   `related_name="managed_warehouses"`); `is_active` (`BooleanField(default=True)`); and
   `created_at`/`updated_at` timestamps. `wh_active_name_idx` indexes `(is_active, name)` for
   active lookups.
2. **Category hierarchy.** `ProductCategory` stores `name` (`max_length=255`), an optional
   self-referencing `parent` FK (`on_delete=PROTECT`, `related_name="children"`), `is_active`,
   and timestamps. The hierarchy uses an adjacency list: roots have `parent_id = NULL`, and
   children may nest to any supported depth.
3. **Uniqueness and cycle protection.** Partial unique constraints enforce unique `(parent, name)`
   siblings and unique root names. A check constraint rejects a row whose `parent_id` equals its
   own `id`; `clean()` rejects self-parenting, missing parents, and moves under a descendant. The
   database constraints cover direct invalid links; cycle validation is enforced by model and
   application writes.
4. **Deletion versus deactivation.** Retirement is `is_active=False`. Active lists, pickers, and
   operational commands query `is_active=True`; historical screens and reports read rows without
   that filter. Referenced rows are never hard-deleted: `Warehouse.manager`,
   `ProductCategory.parent`, and future inventory FKs use `PROTECT`, so deletion raises an error
   while references exist. Hard delete is limited to unreferenced rows during controlled data
   correction.
5. **Active filtering and historical reads.** There is no implicit default manager that hides
   inactive rows; callers choose explicitly. Active paths use the active-prefixed indexes, while
   historical paths resolve the same FK to the retained row. A deactivated row remains readable
   and linkable, including its timestamps and manager/parent relations.
6. **Future referential-integrity contract.** `Part.category` will reference `ProductCategory`
   with `PROTECT` and become non-null once categories are mandatory. Inbound and outbound stock
   documents will reference `Warehouse` with `PROTECT`; their lines will reference `Part` with
   `PROTECT`. Documents may snapshot display labels at posting time, but snapshots never replace
   the protected FK. No inventory FK to `Warehouse` or `ProductCategory` may use `CASCADE`.

## 6. Consequences

### Positive

- Historical stock documents keep stable references after master data is retired.
- Multi-level categories are stored without denormalized path columns or tree-rebuild jobs.
- Partial uniqueness permits repeated names under different parents while keeping roots unique.
- Active lookups and parent/child traversal have dedicated indexes.

### Negative / Risks

- Deep category trees need iterative or recursive queries; adjacency lists do not make subtree
  reads a single indexed lookup.
- Application writes must call validation or use service-layer checks; a raw `parent_id` update
  can create a multi-row cycle that the single-row database check does not catch.
- Retired rows accumulate, and inconsistent `is_active` filtering can leak them into active UI.

### Mitigations

- Future services validate category moves inside a transaction and call `full_clean()`.
- Active read paths use explicit `is_active=True` filters; historical paths are documented.
- The ERD and this ADR define the `PROTECT` contract before Part/stock models are implemented.

## 7. Rejected Options

| Option | Reason for rejection |
| --- | --- |
| Option A | Failed historical integrity and referential integrity (D1, D2). |
| Option C | Failed query simplicity and maintenance cost (D3, D5) due to row moves and joins. |

## 8. Proof of Concept / Validation

- **Branch:** `213-docs/inventory-structure-adr`
- **Scope of the PoC:** Documentation-only change aligned with implementation issue #214.
- **Acceptance criteria:** ADR covers fields, relations, deactivation, history, and referential
  integrity; ERD covers current and planned entities; knowledge-base indexes link both documents.
- **Evidence:** Cross-checked against `backend/app/inventory/models.py` and
  `backend/app/inventory/migrations/0001_initial.py`; link and line-width checks pass.

## 9. References

- ADR 0002 — Database Engine: `knowledge-base/adr/0002-database-engine.md`
- ADR 0003 — Auth Persistence Schema: `knowledge-base/adr/0003-auth-persistence-schema.md`
- Inventory ERD: `knowledge-base/diagrams/inventory-erd.md`
- Implementation issue #214: https://github.com/AirPart/airpart-backend/issues/214
- Django model fields and `on_delete`: <https://docs.djangoproject.com/en/5.2/ref/models/fields/>
- Django constraints: <https://docs.djangoproject.com/en/5.2/ref/models/constraints/>
- Django model indexes: <https://docs.djangoproject.com/en/5.2/ref/models/options/>

## 10. Review Trigger

The Part-model trigger below was resolved by the 2026-12-28 amendment. Reopen this decision when
stock-document models are designed, when category depth or traversal volume requires a closure
table or recursive CTE strategy, when an operational flow needs hard-delete or retention
exceptions, or when active filtering indexes no longer satisfy query plans.

## 11. Amendments / Updates [2026-12-28 / #243]

### Part master fields, SKU/barcode uniqueness, and primary unit of measure

The future `Part` contract in section 5.6 is now implemented for item-master fields; stock
documents remain future work.

1. **Part fields.** `Part` stores `name` (`CharField(max_length=255)`), optional `category` FK to
   `ProductCategory` (`null=True`, `blank=True`, `on_delete=PROTECT`, `related_name="parts"`),
   `sku` (`CharField(max_length=64)`), `barcode` (`CharField(max_length=64)`), `primary_uom`
   (`CharField(max_length=16)`, choices `pcs`/`kg`/`meters`, default `pcs`), `is_active`
   (`default=True`), and `created_at`/`updated_at`. `part_active_name_idx` indexes
   `(is_active, name)`.
2. **Uniqueness and normalization.** `sku` and `barcode` are required, trimmed, and unique.
   SKU uniqueness is case-insensitive through a database unique constraint on `Lower("sku")`
   plus service validation; barcode duplicates are rejected by the unique constraint and service.
   Duplicate or invalid values raise field-specific `ValidationError` messages.
3. **Unit-of-measure validation and exposure.** `UnitOfMeasure` is the single source of supported
   values (`pcs`, `kg`, `meters`). Model validation, the service layer, and the DRF serializer
   reject unsupported values. The API returns both the stored value and display label and exposes
   the choices endpoint; the parts UI renders a UoM selector and labels stock with the selected
   unit.
4. **Service and API.** `PartService` owns create/update validation, duplicate checks, transaction
   handling, and targeted `IntegrityError` mapping following the warehouse/category services.
   Protected `/api/parts/` endpoints enforce `parts:read` for reads, `parts:create` for creation,
   and `parts:update` for updates through the existing RBAC guard.
5. **Migration and ERD.** Reversible migration `0002_part` adds `inventory_part`; the inventory
   ERD reflects `Part` as implemented while stock documents remain planned with `PROTECT`
   references.

## 12. Amendments / Updates [2026-12-31 / #245]

### Inbound receipt header and supplier representation

The first stock-document header is implemented as `InboundReceipt` in `app.inventory`. Line items
and stock posting remain separate follow-up slices (#246/#247); outbound documents remain future
work.

1. **Inbound receipt fields.** `InboundReceipt` stores `supplier`
   (`CharField(max_length=255)`, required), `warehouse` (FK to `Warehouse`,
   `on_delete=PROTECT`, related name `inbound_receipts`), `reference_document`
   (`CharField(max_length=255)`, optional, default empty), `date` (`DateField`, defaulting to
   the current local date), `status` (`CharField(max_length=16)`, choices
   `draft`/`finalized`, default `draft`), and `created_at`/`updated_at` timestamps.
2. **Supplier representation.** No supplier master exists yet; supplier profile registration is
   tracked in US-SAL-01 (#253). To keep inbound receipts usable now, `supplier` stores a required
   trimmed supplier name/reference as text instead of inventing a partial supplier model. A future
   supplier-master migration may introduce a protected FK while preserving captured values.
3. **Validation and lifecycle.** The service requires a non-blank supplier, normalizes text
   values, and reuses active-warehouse validation for the destination. Creation always produces
   a `draft`; finalization and atomic stock increases are deferred to #247.
4. **Indexes and deletion.** `(status, date)` and `(warehouse, status)` indexes support listing
   and operational filters. Warehouse deletion remains protected while receipts reference it.
5. **Migration and ERD.** Reversible migration `0003_inboundreceipt` adds `inventory_inboundreceipt`;
   the inventory ERD marks `inbound_receipts` as implemented while line items and outbound
   documents remain future work.

## 13. Amendments / Updates [2027-01-01 / #246]

### Inbound receipt line items, quantities, unit prices, and totals

Inbound receipt item rows are implemented as `InboundReceiptItem` in `app.inventory`. A generic
shared `stock_document_lines` abstraction remains future work for outbound documents and other
stock documents.

1. **Line fields.** `InboundReceiptItem` stores `inbound_receipt` (FK to `InboundReceipt`,
   `on_delete=CASCADE`, related name `items`), `part` (FK to `Part`, `on_delete=PROTECT`, related
   name `inbound_receipt_items`), `quantity` (`DecimalField(max_digits=14, decimal_places=3)`),
   and `unit_price` (`DecimalField(max_digits=14, decimal_places=2)`). The header owns its items
   as a composition; deleting a receipt removes its items, while deleting a referenced part is
   blocked.
2. **Numeric rules.** `quantity` must be positive (`> 0`) and `unit_price` must be non-negative
   (`>= 0`). Both values must be finite decimals; database check constraints mirror the service
   validation. Quantities use three decimal places to support `pcs`, `kg`, and `meters`.
3. **Totals.** `line_total` is derived as `quantity * unit_price`, quantized to two decimal
   places with `ROUND_HALF_UP`. The document `total` is the sum of its line totals quantized to
   two decimal places. Totals are not stored, avoiding drift when lines change.
4. **Validation and atomicity.** The service requires a non-empty item list, resolves a saved
   active `Part` for each row, validates finite decimal values and model constraints, and creates
   the header and all items inside one transaction. Any invalid row rolls back the whole receipt.
5. **API and UI contract.** The API response exposes `items` (`part`, `part_name`, `part_sku`,
   `quantity`, `unit_price`, `line_total`) and `total`; creation accepts an `items` list.
   `GET /api/inbound-receipts/` still requires `inventory:view`; creation still requires
   `inventory:manage`.
6. **Migration and ERD.** Reversible migration `0004_inboundreceiptitem` adds
   `inventory_inboundreceiptitem`; the inventory ERD reflects the implemented line-items relation
   and derived totals.
