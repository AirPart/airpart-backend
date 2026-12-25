# Knowledge Base

Institutional knowledge for the AirPart ERP backend: decisions, runbooks and
domain notes that must survive beyond individual conversations.

| Directory / File                                              | Purpose                                                             | Naming                           |
| :------------------------------------------------------------ | :------------------------------------------------------------------ | :------------------------------- |
| [`adr/`](./adr/README.md)                                     | Architecture Decision Records — why the system is built this way    |                                  |
| [`research/`](research/README.md)                             | Investigation notes, benchmarks, vendor comparisons, spike findings | `YYYY-MM-DD-kebab-case-topic.md` |
| [`diagrams/`](diagrams/README.md)                             | Architecture and data-model diagrams, as editable source            | `kebab-case-name.ext`            |
| [Auth audit events](./auth-audit-events.md)                   | Where each audit event is recorded and verified                     | auth-audit-events.md             |
| [Audit retention policy](../docs/security/audit-retention.md) | Retention, archival, purge, and access policy for auth audit logs   | `audit-retention.md`             |
| [RBAC Matrix](./rbac-matrix.md)                               | Canonical roles and permission matrix (Release 1, ADR 0011)         | `rbac-matrix.md`                 |
| [Inventory ADR](./adr/0016-inventory-structure.md) | Inventory structure decision | `0016-inventory-structure.md` |
| [Inventory ERD](./diagrams/inventory-erd.md) | Warehouse/category and stock schema | `inventory-erd.md` |

## Rules

- Decisions go to `adr/`, procedures go to `runbooks/`, business rules go to `domain/`.
- No duplication: one source of truth per topic, other places link to it.
- Anything that took more than a day to figure out belongs here.

Contributor-facing workflow: [`../CONTRIBUTING.md`](../CONTRIBUTING.md).
