# ADR 0012 — Role Assignment Source of Truth and Synchronization Strategy

- **Status:** Accepted
- **Date:** 2026-12-19
- **Decision owner:** Backend Engineer (mamad)
- **Scope:** Backend ERP (`app.authz`, role assignment workflow)
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/105
- **Supersedes:** —

---

## 1. Context

The authorization system currently operates with three parallel role representations that are not synchronized:

1. **`User.role` (CharField):** A legacy string field on the User model (e.g., `"admin"`, `"warehouse"`). This field is not referenced by any authorization enforcement logic and exists only for historical reasons.

2. **`authz.UserRole` (DB Model):** A proper many-to-many relationship between Users and Roles via the `UserRole` junction table. This is populated by `seed_authz.py` during setup and by the `/api/authz/users/{id}/roles/` endpoint at runtime. It is used for displaying assigned roles in the UI but **not used for runtime authorization**.

3. **`authz/policy.csv` (Casbin Policy):** The **only** data source actually used for runtime authorization checks. The Casbin enforcer reads this static file to evaluate `is_allowed(subject, domain, object, action)` calls.

**The Problem:**

When a role is assigned via the API endpoint (`POST /api/authz/users/{id}/roles/`):

- A `UserRole` record is created in the database.
- An audit log entry is recorded.
- **But the Casbin `policy.csv` file remains unchanged.**

This creates a critical inconsistency: the user appears to have the role in the database and audit logs, but **they have no actual permissions** because Casbin does not recognize the assignment. The audit trail becomes misleading, suggesting authorization that never took effect.

**Current State Analysis:**

- ADR 0001 established Casbin + Django as the RBAC stack.
- ADR 0009 moved to database-driven RBAC with caching for performance.
- ADR 0011 established canonical permission codes and drift detection.
- However, **no mechanism exists to synchronize UserRole assignments into the Casbin policy**.

**Blocking Issues:**

- Issue #108 requires role assignment functionality with audit logging.
- Without a source-of-truth decision, implementing the endpoint produces misleading audit trails.
- Three competing systems create confusion for maintainers and future developers.

## 2. Decision Drivers

| #   | Driver                          | Weight | Why it matters                                                                 |
| --- | ------------------------------- | ------ | ------------------------------------------------------------------------------ |
| D1  | Authorization Correctness       | 5      | Assigned roles must grant actual permissions; audit logs must reflect reality. |
| D2  | Maintainability & Single Source | 5      | One authoritative source eliminates drift and simplifies reasoning.            |
| D3  | Performance & Latency           | 4      | Authorization checks happen on every request; policy loading must be fast.     |
| D4  | Implementation Complexity       | 3      | Solution must be achievable by a single maintainer without extensive refactor. |
| D5  | Backward Compatibility          | 3      | Existing seed data and manual policy.csv entries must continue to work.        |

## 3. Options Considered

### Option A — Database as Source of Truth with Policy Regeneration

Make `UserRole` and `RolePermission` the authoritative source. Generate `policy.csv` from the database on every mutation (via signals or explicit regeneration).

**Implementation:**

```python
def regenerate_casbin_policy():
    """Rebuild policy.csv from UserRole and RolePermission tables."""
    with open('authz/policy.csv', 'w') as f:
        f.write('p, subject, domain, object, action\n')
        for user_role in UserRole.objects.select_related('user', 'role'):
            for role_perm in RolePermission.objects.filter(role=user_role.role):
                subject = f"{user_role.user.username}@{user_role.user.domain}"
                domain = user_role.user.domain
                obj = role_perm.permission.resource
                action = role_perm.permission.action
                f.write(f'p, {subject}, {domain}, {obj}, {action}\n')

    # Reload Casbin enforcer
    enforcer.load_policy()
```

Trigger regeneration via:

- Django signals (`post_save` on `UserRole`, `RolePermission`)
- Or explicit call after bulk operations

**Strengths:**

- Database becomes single source of truth for roles and permissions.
- UI, API, and runtime authorization all read from the same source.
- Role assignments via API immediately grant permissions.
- Aligns with ADR 0009's database-driven RBAC philosophy.

**Weaknesses:**

- File I/O on every role mutation (mitigated by infrequent writes).
- Requires careful signal handling to avoid race conditions.
- Manual policy.csv entries made outside ORM would be lost on regeneration.

---

### Option B — Casbin Policy as Source of Truth (Status Quo)

Keep `policy.csv` as the authoritative source. Treat `UserRole` as a read-only display layer that mirrors the policy file. The assignment endpoint would write to both the database and `policy.csv` directly.

**Implementation:**

```python
def assign_role(user, role):
    # 1. Create UserRole record (for UI display)
    UserRole.objects.get_or_create(user=user, role=role)

    # 2. Write to policy.csv
    with open('authz/policy.csv', 'a') as f:
        for perm in role.permissions.all():
            subject = f"{user.username}@{user.domain}"
            f.write(f'p, {subject}, {user.domain}, {perm.resource}, {perm.action}\n')

    # 3. Reload enforcer
    enforcer.load_policy()
```

**Strengths:**

- Policy file remains the single source of truth for runtime checks.
- No complex synchronization logic needed.
- Manual policy.csv edits remain valid.

**Weaknesses:**

- Two separate write operations (DB + file) introduce consistency risk.
- File append operations are error-prone (duplicates, corruption).
- Revocation becomes complex (must parse and rewrite entire file).
- Violates ADR 0009's principle of database-driven authorization.

---

### Option C — Dual System with Manual Synchronization (Reject)

Keep both systems independent. Require administrators to manually edit `policy.csv` after assigning roles in the UI.

**Strengths:**

- No code changes required.
- Maximum flexibility for edge cases.

**Weaknesses:**

- Guaranteed drift between database and runtime policy.
- Error-prone manual process.
- Misleading audit logs (role assigned but no permissions granted).
- Violates the principle of single source of truth.

---

## 4. Comparison

| Criterion                     | Weight | Option A | Option B | Option C |
| ----------------------------- | ------ | -------- | -------- | -------- |
| D1: Authorization Correctness | 5      | 5 (25)   | 4 (20)   | 2 (10)   |
| D2: Single Source of Truth    | 5      | 5 (25)   | 3 (15)   | 1 (5)    |
| D3: Performance               | 4      | 4 (16)   | 4 (16)   | 5 (20)   |
| D4: Implementation Complexity | 3      | 3 (9)    | 3 (9)    | 5 (15)   |
| D5: Backward Compatibility    | 3      | 4 (12)   | 5 (15)   | 5 (15)   |
| **Weighted total**            |        | **87**   | **75**   | **65**   |

## 5. Decision

Adopt **Option A: Database as Source of Truth with Policy Regeneration**.

**Implementation Plan:**

1. **Create `regenerate_casbin_policy()` function** in `app.authz.services.policy_sync.py`:
   - Query all `UserRole` and `RolePermission` relationships
   - Generate `policy.csv` from database state
   - Call `enforcer.load_policy()` to reload rules

2. **Trigger regeneration automatically via Django signals:**
   - `post_save` and `post_delete` on `UserRole`
   - `post_save` and `post_delete` on `RolePermission`
   - Signals call `regenerate_casbin_policy()` asynchronously (or synchronously for MVP)

3. **Provide management command for manual sync:**

   ```bash
   python manage.py sync_casbin_policy
   ```

4. **Migration path for existing manual policy.csv entries:**
   - Run a one-time script to import existing policy.csv entries into `UserRole`/`RolePermission` tables
   - After import, delete manual entries and rely solely on database generation

5. **Deprecate `User.role` field:**
   - Add migration to remove the field (breaking change deferred to v2.0)
   - For now, leave it as unused but document deprecation

6. **Update seed_authz.py:**
   - After seeding `UserRole` and `RolePermission`, call `regenerate_casbin_policy()`
   - Ensure seeded data produces correct policy.csv

## 6. Consequences

### Positive

- **Single source of truth:** Database is authoritative for both UI and runtime authorization.
- **Immediate effect:** Role assignments via API instantly grant permissions (after policy reload).
- **Audit trail accuracy:** Recorded role assignments match actual granted permissions.
- **Simplified revocation:** Delete `UserRole` record → regenerate policy → permissions removed.
- **Aligns with ADR 0009:** Completes the transition to database-driven RBAC.

### Negative / Risks

- **File I/O overhead:** Every role mutation triggers policy file rewrite and enforcer reload.
- **Signal complexity:** Must handle signal recursion and race conditions carefully.
- **Manual policy.csv edits lost:** Any hand-written policy entries outside ORM will be overwritten.

### Mitigations

- **Performance:** Role assignments are infrequent (administrative operations, not per-request). File I/O impact is negligible. For high-frequency scenarios, batch regeneration or queue-based approach can be added later.
- **Signal safety:** Use `transaction.on_commit()` to ensure regeneration happens after successful DB commit. Add signal flag to prevent recursion.
- **Manual edits:** Document that all policy entries must be managed via Django ORM. Provide migration script to import legacy entries before cutover.

## 7. Rejected Options

| Option   | Reason for rejection                                                                 |
| -------- | ------------------------------------------------------------------------------------ |
| Option B | Dual writes (DB + file) introduce consistency risks; violates ADR 0009 principles.   |
| Option C | Guaranteed drift between systems; misleading audit logs; unacceptable manual burden. |

## 8. Proof of Concept / Validation

- **Branch:** `108-feat/policy-regeneration-service`
- **Scope of the PoC:**
  1. Implement `regenerate_casbin_policy()` function
  2. Add Django signals to trigger regeneration on `UserRole` mutations
  3. Create management command `sync_casbin_policy`
  4. Write integration test verifying role assignment grants actual permissions
- **Acceptance criteria:**
  - After `UserRole.objects.create(user=u, role=r)`, `is_allowed()` returns True for role's permissions
  - After `UserRole.objects.filter(user=u, role=r).delete()`, `is_allowed()` returns False
  - `policy.csv` contents match database state after regeneration
  - No duplicate policy entries after multiple regenerations
- **Evidence:** Integration test output showing permission enforcement before/after role assignment

## 9. References

- ADR 0001 (Auth and RBAC stack): https://github.com/AirPart/airpart-backend/blob/dev/knowledge-base/adr/0001-auth-rbac-stack.md
- ADR 0009 (Service enforcement and caching): https://github.com/AirPart/airpart-backend/blob/dev/knowledge-base/adr/0009-rbac-service-enforcement-and-caching.md
- PyCasbin Documentation: https://casbin.org/docs/en/overview
- Django Signals: https://docs.djangoproject.com/en/5.2/topics/signals/
- Issue #108: https://github.com/AirPart/airpart-backend/issues/108

## 10. Review Trigger

Reopen this decision if:

- Role assignment frequency exceeds 100 mutations/minute (file I/O becomes bottleneck)
- Policy file size exceeds 10MB (reload time becomes unacceptable)
- Requirement emerges for real-time policy updates across distributed backend instances (requires policy storage in Redis/DB instead of file)
