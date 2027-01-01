# ERD: Inventory Structure and Deactivation

**Status:** Accepted
**Related ADR:** [ADR 0016](../adr/0016-inventory-structure.md)
**Scope:** Warehouse, ProductCategory, Part, InboundReceipt, and InboundReceiptItem persistence
**Database Targets:** SQLite (local development) / PostgreSQL (production)

---

## 1. Purpose

This document describes the implemented inventory schema in `app.inventory` and the
referential-integrity contract for planned stock-document models. Entities and relations marked
`future` are design requirements; they are not migrations that exist yet. `Warehouse`,
`ProductCategory`, `Part`, `InboundReceipt`, and `InboundReceiptItem` are implemented.

`accounts_user` represents the existing `AUTH_USER_MODEL` (`accounts.User`) referenced through
Django's `settings.AUTH_USER_MODEL`.

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    accounts_user ||--o{ warehouses : "manages (PROTECT)"
    product_categories ||--o{ product_categories : "parent of (PROTECT)"
    product_categories ||--o{ parts : "classifies (PROTECT)"
    warehouses ||--o{ inbound_receipts : "destination for (PROTECT)"
    inbound_receipts ||--o{ inbound_receipt_items : "contains (CASCADE)"
    parts ||--o{ inbound_receipt_items : "referenced by (PROTECT)"

    accounts_user {
        bigint id PK
        string username UK
        string email
    }

    warehouses {
        bigint id PK
        string name "max 255"
        text address
        bigint manager_id FK "accounts_user.id, PROTECT"
        boolean is_active "default true"
        datetime created_at
        datetime updated_at
    }

    product_categories {
        bigint id PK
        string name "max 255"
        bigint parent_id FK "product_categories.id, nullable, PROTECT"
        boolean is_active "default true"
        datetime created_at
        datetime updated_at
    }

    parts {
        bigint id PK
        string name "max 255"
        bigint category_id FK "product_categories.id, nullable, PROTECT"
        string sku "max 64, unique case-insensitive"
        string barcode "max 64, unique"
        string primary_uom "pcs | kg | meters, default pcs"
        boolean is_active "default true"
        datetime created_at
        datetime updated_at
    }

    inbound_receipts {
        bigint id PK
        string supplier "max 255"
        bigint warehouse_id FK "warehouses.id, PROTECT"
        string reference_document "max 255, optional"
        date date
        string status "draft | finalized"
        datetime created_at
        datetime updated_at
    }

    inbound_receipt_items {
        bigint id PK
        bigint inbound_receipt_id FK "inbound_receipts.id, CASCADE"
        bigint part_id FK "parts.id, PROTECT"
        decimal quantity "max 14,3, > 0"
        decimal unit_price "max 14,2, >= 0"
    }
```

## 3. Implemented Tables

### 3.1 `warehouses`

| Field | Definition | Constraints and notes |
| --- | --- | --- |
| `id` | `BigAutoField` | Primary key |
| `name` | `CharField(max_length=255)` | Required |
| `address` | `TextField` | Required |
| `manager_id` | FK to `accounts_user.id` | Not null, `PROTECT`, related `managed_warehouses` |
| `is_active` | `BooleanField(default=True)` | Deactivate instead of deleting referenced rows |
| `created_at` | `DateTimeField(auto_now_add=True)` | Insert timestamp |
| `updated_at` | `DateTimeField(auto_now=True)` | Update timestamp |

Index `wh_active_name_idx` covers `(is_active, name)` for active warehouse lookups.

### 3.2 `product_categories`

| Field | Definition | Constraints and notes |
| --- | --- | --- |
| `id` | `BigAutoField` | Primary key |
| `name` | `CharField(max_length=255)` | Required; unique among siblings or roots |
| `parent_id` | Self-FK to `product_categories.id` | Nullable, `PROTECT`, related `children` |
| `is_active` | `BooleanField(default=True)` | Deactivate instead of deleting referenced rows |
| `created_at` | `DateTimeField(auto_now_add=True)` | Insert timestamp |
| `updated_at` | `DateTimeField(auto_now=True)` | Update timestamp |

Constraints:

- `uniq_category_parent_name`: unique `(parent_id, name)` where `parent_id` is not null.
- `uniq_category_root_name`: unique `(name)` where `parent_id` is null.
- `category_parent_not_self`: `parent_id` cannot equal the row's own `id`.
- `clean()` rejects self-parenting, missing parents, and moves under a descendant.

Indexes:

- `cat_active_name_idx` covers `(is_active, name)` for active category lookups.
- `cat_parent_active_idx` covers `(parent_id, is_active)` for child traversal and active filters.

### 3.3 `parts`

| Field | Definition | Constraints and notes |
| --- | --- | --- |
| `id` | `BigAutoField` | Primary key |
| `name` | `CharField(max_length=255)` | Required |
| `category_id` | FK to `product_categories.id` | Nullable, `PROTECT`, related `parts` |
| `sku` | `CharField(max_length=64)` | Required; unique; case-insensitive uniqueness via lower constraint |
| `barcode` | `CharField(max_length=64)` | Required; unique |
| `primary_uom` | `CharField(max_length=16)` | Choices `pcs`, `kg`, `meters`; default `pcs` |
| `is_active` | `BooleanField(default=True)` | Deactivate instead of deleting referenced rows |
| `created_at` | `DateTimeField(auto_now_add=True)` | Insert timestamp |
| `updated_at` | `DateTimeField(auto_now=True)` | Update timestamp |

Constraints:

- Field unique constraints reject duplicate `sku` and `barcode` values.
- `uniq_part_sku_ci`: unique `Lower("sku")` rejects case-only SKU duplicates.
- Index `part_active_name_idx` covers `(is_active, name)` for active part lookups.

### 3.4 `inbound_receipts`

| Field | Definition | Constraints and notes |
| --- | --- | --- |
| `id` | `BigAutoField` | Primary key |
| `supplier` | `CharField(max_length=255)` | Required supplier name/reference; supplier master is future work |
| `warehouse_id` | FK to `warehouses.id` | Not null, `PROTECT`, related `inbound_receipts` |
| `reference_document` | `CharField(max_length=255)` | Optional; defaults to empty string |
| `date` | `DateField` | Defaults to current local date |
| `status` | `CharField(max_length=16)` | Choices `draft`, `finalized`; default `draft` |
| `created_at` | `DateTimeField(auto_now_add=True)` | Insert timestamp |
| `updated_at` | `DateTimeField(auto_now=True)` | Update timestamp |

Indexes `rec_status_date_idx` and `rec_wh_status_idx` cover `(status, date)` and
`(warehouse, status)` for listing and operational filters.

### 3.5 `inbound_receipt_items`

| Field | Definition | Constraints and notes |
| --- | --- | --- |
| `id` | `BigAutoField` | Primary key |
| `inbound_receipt_id` | FK to `inbound_receipts.id` | Not null, `CASCADE`, related `items` |
| `part_id` | FK to `parts.id` | Not null, `PROTECT`, related `inbound_receipt_items` |
| `quantity` | `DecimalField(max_digits=14, decimal_places=3)` | Positive; `rec_item_qty_positive` |
| `unit_price` | `DecimalField(max_digits=14, decimal_places=2)` | Non-negative; `rec_item_price_nonnegative` |

`line_total` is derived as `quantity * unit_price`, quantized to two decimal places with
`ROUND_HALF_UP`. The receipt `total` is the sum of its line totals. Totals are not persisted.

## 4. Relationships and Future Contract

| Relation | Cardinality | Delete rule | Purpose |
| --- | --- | --- | --- |
| `accounts_user` → `warehouses` | 1:N | `PROTECT` | One user can manage many warehouses. |
| `product_categories` → `product_categories` | 1:N | `PROTECT` | Optional parent/child category hierarchy. |
| `product_categories` → `parts` | 1:N | `PROTECT` | Classifies parts under a category. |
| `warehouses` → `inbound_receipts` | 1:N | `PROTECT` | Destination warehouse for inbound receipts. |
| `inbound_receipts` → `inbound_receipt_items` | 1:N | `CASCADE` | Receipt owns its line items. |
| `parts` → `inbound_receipt_items` | 1:N | `PROTECT` | Line item references the part. |

`inbound_receipts` is implemented as the inbound document header and `inbound_receipt_items` as
its line items; stock posting and outbound documents remain future work. Future transitions must
keep the warehouse FK on the document and the part FK on lines protected; no master-data FK may
use `CASCADE`. Documents may snapshot display labels for historical rendering, but protected
master-data FKs remain the source of truth.

## 5. Lifecycle and Read Semantics

- **Deactivate:** set `is_active=False`. The row, timestamps, and relations remain intact.
- **Active reads:** filter `is_active=True`; use the active-prefixed indexes.
- **Historical reads:** omit the active filter and resolve the retained FK.
- **Delete:** blocked by `PROTECT` while references exist; hard delete is limited to unreferenced
  rows during controlled data correction.
- **Cycle validation:** database constraints reject direct self-parenting; application/model
  validation must reject descendant cycles on writes.

## 6. References

- [ADR 0016 — Inventory Structure Model and Deactivation Semantics](../adr/0016-inventory-structure.md)
- `backend/app/inventory/models.py`
- `backend/app/inventory/migrations/0001_initial.py`
- `backend/app/inventory/migrations/0002_part.py`
- `backend/app/inventory/migrations/0003_inboundreceipt.py`
- `backend/app/inventory/migrations/0004_inboundreceiptitem.py`
- Issue #213: https://github.com/AirPart/airpart-backend/issues/213
- Issue #214: https://github.com/AirPart/airpart-backend/issues/214
- Issue #243: https://github.com/AirPart/airpart-backend/issues/243
- Issue #245: https://github.com/AirPart/airpart-backend/issues/245
- Issue #246: https://github.com/AirPart/airpart-backend/issues/246
