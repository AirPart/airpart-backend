# AirPart RBAC Permission Matrix (Release 1)

This document defines the canonical mapping between system roles and functional permissions
for Release 1 of the AirPart aviation ERP system, conforming to ADR 0011.

## Scope (Release 1)
- **Target Modules:** Warehouse Inventory, Aircraft Parts, and Sales Operations.
- **Active Roles:** `admin`, `warehouse`, and `sales`.
- Future roles (e.g. `finance`, `hr`) will be integrated in subsequent milestones.

## Permission Codes

| Permission Code | Domain | Description |
|---|---|---|
| `parts:read` | Aircraft Parts | View aircraft and helicopter part records and airworthiness tags |
| `parts:create` | Aircraft Parts | Register new aircraft components and serial logs |
| `parts:update` | Aircraft Parts | Update component status, stock locations, or maintenance tags |
| `parts:delete` | Aircraft Parts | Mark part for quarantine or scrap disposal |
| `inventory:view` | Inventory | Access warehouse inventory dashboard and part balances |
| `inventory:manage` | Inventory | Perform stock adjustments, transfers, and shelf allocation |
| `sales:manage` | Sales | Manage customer purchase orders and quote aviation components |
| `roles:assign` | Role Administration | Assign roles to users |
| `audit:view` | Audit Log | View authentication audit log records |
| `security:manage_settings` | Security Settings | Access security settings and password controls |

## Role Permission Matrix

| Permission | admin | warehouse | sales |
|---|:---:|:---:|:---:|
| `parts:read` | ✅ | ✅ | ✅ |
| `parts:create` | ✅ | ✅ | ❌ |
| `parts:update` | ✅ | ✅ | ❌ |
| `parts:delete` | ✅ | ❌ | ❌ |
| `inventory:view` | ✅ | ✅ | ✅ |
| `inventory:manage` | ✅ | ✅ | ❌ |
| `sales:manage` | ✅ | ❌ | ✅ |
| `roles:assign` | ✅ | ❌ | ❌ |
| `audit:view` | ✅ | ❌ | ❌ |
| `security:manage_settings` | ✅ | ❌ | ❌ |
