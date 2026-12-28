# ERD: Inventory Structure and Deactivation

**Status:** Accepted
**Related ADR:** [ADR 0016](../adr/0016-inventory-structure.md)
**Scope:** Warehouse, ProductCategory, and Part persistence plus planned inventory references
**Database Targets:** SQLite (local development) / PostgreSQL (production)

---

## 1. Purpose

This document describes the implemented inventory master-data schema in `app.inventory` and the
referential-integrity contract for planned stock-document models. Entities and relations marked
`future` are design requirements; they are not migrations that exist yet. `Warehouse`,
`ProductCategory`, and `Part` are implemented.

`accounts_user` represents the existing `AUTH_USER_MODEL` (`accounts.User`) referenced through
Django's `settings.AUTH_USER_MODEL`.

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    accounts_user ||--o{ warehouses : "manages (PROTECT)"
    product_categories ||--o{ product_categories : "parent of (PROTECT)"
    product_categories ||--o{ parts : "classifies (PROTECT)"
    warehouses ||--o{ stock_documents : "stores (future, PROTECT)"
    stock_documents ||--|{ stock_document_lines : "contains (future)"
    parts ||--o{ stock_document_lines : "referenced by (future, PROTECT)"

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

    stock_documents {
        bigint id PK
        string direction "future: inbound or outbound"
        bigint warehouse_id FK "future, PROTECT"
        datetime posted_at
    }

    stock_document_lines {
        bigint id PK
        bigint document_id FK
        bigint part_id FK "future, PROTECT"
        decimal quantity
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

## 4. Relationships and Future Contract

| Relation | Cardinality | Delete rule | Purpose |
| --- | --- | --- | --- |
| `accounts_user` → `warehouses` | 1:N | `PROTECT` | One user can manage many warehouses. |
| `product_categories` → `product_categories` | 1:N | `PROTECT` | Optional parent/child category hierarchy. |
| `product_categories` → `parts` | 1:N | `PROTECT` | Classifies parts under a category. |
| `warehouses` → `stock_documents` (future) | 1:N | `PROTECT` | Inbound/outbound document warehouse. |
| `parts` → `stock_document_lines` (future) | 1:N | `PROTECT` | Line references the part. |
| `stock_documents` → `stock_document_lines` (future) | 1:N | Composition | Document owns its lines. |

`stock_documents` represents both inbound and outbound documents through a `direction` field.
Future transitions must keep the warehouse FK on the document and the part FK on lines protected;
no master-data FK may use `CASCADE`. Documents may snapshot display labels for historical
rendering, but the protected FK remains the source of truth.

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
- Issue #213: https://github.com/AirPart/airpart-backend/issues/213
- Issue #214: https://github.com/AirPart/airpart-backend/issues/214
- Issue #243: https://github.com/AirPart/airpart-backend/issues/243
