# ADR 0009 — RBAC Domain Service Enforcement and Invalidation Caching

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decision owner:** Backend Engineer (mamad)
- **Scope:** Backend ERP (`app.authz`, `app.accounts`, DRF views)
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/94
- **Supersedes:** —

---

## 1. Context

The initial authorization PoC relied on a static `policy.csv` file with PyCasbin. In an ERP system
for aircraft and helicopter parts with dynamic branch allocations, staff changes, and real-time
revocations, static authorization files are insufficient. Furthermore:

1. Database models (`Role`, `Permission`, `UserRole`, `RolePermission`) are already migrated (`authz 0001`).
2. Endpoints require declarative enforcement (e.g. `@require_permission('inventory:item:create')`).
3. Evaluated permissions must be fast (cached) to prevent join-heavy queries on every request.
4. Changes to roles or user assignments must immediately invalidate the corresponding cache entries.
5. Inactive users (`is_active = False`) must be rejected immediately regardless of valid JWT tokens.

## 2. Decision Drivers

| #   | Driver                                | Weight | Why it matters                                               |
| --- | ------------------------------------- | ------ | ------------------------------------------------------------ |
| D1  | Performance & Latency                 | 5      | RBAC checks happen on every request; DB overhead must be ~0. |
| D2  | Clean Architecture & Testability      | 5      | Logic must reside in a domain service, independent of DRF.   |
| D3  | Immediate Consistency on Revocation   | 4      | Role or permission revocations must take effect immediately. |
| D4  | Simplicity and Low Maintenance Burden | 4      | Single maintainer; minimal third-party adapter complexity.   |

## 3. Options Considered

### Option A — Direct DRF BasePermission with Raw Queries

Resolve user permissions on each request directly inside a DRF `BasePermission.has_permission` class.

- **Strengths:** Native to DRF, quick to write.
- **Weaknesses:** Couples business rules to web views; causes N+1 SQL queries without caching.

### Option B — Clean Domain Service with Layered Cache and Signal Invalidation (Chosen)

Encapsulate all evaluation inside `PermissionEnforcementService` under `app.authz.services`.
Provide a clean decorator/permission-class for DRF, cache resolved permission sets in Django's cache
backend (`LocMemCache` in dev/test, Redis in production), and invalidate keys via post-save signals.

- **Strengths:** Clean separation of concerns, testable with unit tests, O(1) cached lookup.
- **Weaknesses:** Requires explicit invalidation hooks (signals or service-level triggers).

### Option C — Casbin SQLAlchemy/Django ORM Adapter

Keep Casbin engine and replace `policy.csv` with `casbin-django-orm-adapter`.

- **Strengths:** Reuses existing Casbin engine syntax.
- **Weaknesses:** Added dependency, impedance mismatch with existing custom authz models.

## 4. Comparison

| Criterion                    | Weight | Option A | Option B | Option C |
| ---------------------------- | ------ | -------- | -------- | -------- |
| D1: Latency & Caching        | 5      | 2 (10)   | 5 (25)   | 4 (20)   |
| D2: Clean Architecture       | 5      | 3 (15)   | 5 (25)   | 3 (15)   |
| D3: Immediate Revocation     | 4      | 5 (20)   | 4 (16)   | 3 (12)   |
| D4: Simplicity & Maintenance | 4      | 4 (16)   | 4 (16)   | 2 (8)    |
| **Weighted total**           |        | **61**   | **82**   | **55**   |

## 5. Decision

Adopt **Option B**:

1. Implement `PermissionEnforcementService` handling user active status, DB resolution, and caching.
2. Invalidate cache on mutations of `UserRole` and `RolePermission`.
3. Provide DRF view decorators and permission classes that delegate enforcement to the service.

## 6. Consequences

### Positive

- Predictable and fast endpoint execution via cached permission sets.
- Isolated business logic easily testable with mock/in-memory caches.
- Fully compatible with future Redis deployment without code refactoring.

### Negative / Risks

- Cache desynchronization if permissions are modified outside ORM signal lifecycle (e.g. bulk SQL).

### Mitigations

- Invalidate cache entries through Django ORM signals (`post_save`, `post_delete`) and provide a manual
  `invalidate_user_permissions(user_id)` function for bulk scripts.

## 7. Rejected Options

| Option   | Reason for rejection                                                             |
| -------- | -------------------------------------------------------------------------------- |
| Option A | High DB load per request; tight coupling with DRF request lifecycle.             |
| Option C | Extra dependencies and schema mismatch with already applied `authz 0001` schema. |

## 8. Proof of Concept / Validation

- **Scope:** Unit tests verifying active checks, DB permission retrieval, cache hits, and signal clearing.
- **Acceptance criteria:** Response 401 on unauthenticated, 403 on missing permission, 200 on authorized.

## 9. References

- Django Cache Framework: https://docs.djangoproject.com/en/5.2/topics/cache/
- DRF Permissions: https://www.django-rest-framework.org/api-guide/permissions/

## 10. Review Trigger

Reopened if fine-grained ABAC (Attribute-Based Access Control) or complex condition trees become required.
