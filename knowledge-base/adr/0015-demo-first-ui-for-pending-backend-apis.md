# ADR 0015 — Demo-First UI Slices for Pending Backend APIs

- **Status:** Accepted
- **Date:** 2026-12-19
- **Decision owner:** Frontend Team
- **Scope:** Parts, inventory, sales, and finance approval UI screens
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/177
- **Supersedes:** —

---

## 1. Context

The backend currently exposes authentication, password change, audit logs, role assignment,
and a stub invoice-list endpoint. Parts, inventory, sales, and finance approval models and
endpoints do not exist yet. The ERP frontend nevertheless needs to demonstrate navigation,
permission boundaries, forms, and operational workflows now.

Creating mock Django models or fake endpoints would widen the backend scope and blur the
source-of-truth contract. Blocking the whole UI on backend delivery would prevent review of
the navigation, RBAC presentation, and interaction patterns.

## 2. Decision Drivers

| # | Driver | Weight | Why it matters |
| --- | --- | --- | --- |
| D1 | Honest backend contract | 5 | The UI must not imply APIs that do not exist. |
| D2 | Reviewable RBAC and workflow UX | 5 | Permission gates and flows need early validation. |
| D3 | No backend scope creep | 4 | This issue is a frontend slice; fake APIs add maintenance debt. |
| D4 | Easy replacement when APIs land | 4 | Demo state should be isolated from real API calls. |

## 3. Options Considered

### Option A — Block UI until all backend endpoints exist

- **Strengths:** No temporary data; every screen is live from day one.
- **Weaknesses:** Navigation, RBAC UX, and interaction patterns cannot be reviewed now.
- **Official documentation:** <https://www.django-rest-framework.org/>

### Option B — Add temporary backend models and mock endpoints

- **Strengths:** Screens could call HTTP immediately.
- **Weaknesses:** Scope creep, schema churn, and misleading contracts in the backend.
- **Official documentation:** <https://docs.djangoproject.com/>

### Option C — Local demo dataset with explicit preview notices

- **Strengths:** Frontend slices are usable and testable now; real APIs remain the source of truth.
- **Weaknesses:** Local state resets on reload and is not shared across users.
- **Official documentation:** <https://react.dev/learn/managing-state>

## 4. Comparison

| Criterion | Weight | A | B | C |
| --- | --- | --- | --- | --- |
| Honest backend contract (D1) | 5 | 5 | 2 | 5 |
| Workflow UX validation (D2) | 5 | 1 | 4 | 5 |
| No backend scope creep (D3) | 4 | 5 | 1 | 5 |
| Replacement path (D4) | 4 | 5 | 2 | 4 |
| **Weighted total** | | **69** | **38** | **79** |

Scores: 1 (poor) to 5 (excellent), weighted by driver importance.

## 5. Decision

Adopt Option C: use a typed demo dataset in `frontend/src/data/demo.ts` for screens whose
backend APIs do not exist, and clearly label those screens with `DemoNotice` banners.

1. Audit logs, role assignment, password change, login, and `/api/me` call the real API.
2. Parts, inventory, sales, and finance approval use local state seeded from demo data.
3. Each demo screen keeps its waiting-on-backend scope in the notice text.
4. Replacing a demo screen with a real API is a page-local change behind the same props and
   permissions; no fake backend routes are added.

## 6. Consequences

### Positive

- Reviewers can exercise every permission-gated workflow through one working UI.
- Backend scope stays focused and contracts are not polluted by mock endpoints.
- Charts, tables, forms, and role-specific navigation can be validated before backend delivery.

### Negative / Risks

- Reloading a demo screen loses local edits, which can confuse manual testers.
- Demo-only screens do not exercise real error/loading states for missing endpoints.

### Mitigations

- `DemoNotice` is rendered at the top of every demo-only page.
- Real API screens implement loading, empty, error, and retry states using shared `Feedback`
  and `Toast` primitives.

## 7. Rejected Options

| Option | Reason for rejection |
| --- | --- |
| Option A | Failed workflow UX validation (D2) and left the ERP UI unreviewable. |
| Option B | Failed honest-contract and no-scope-creep criteria (D1, D3). |

## 8. Proof of Concept / Validation

- **Branch:** `177-feat/inventory-and-sales-ui`
- **Scope of the PoC:** Parts/inventory/sales/finance screens with demo data and permission gates.
- **Acceptance criteria:** Role-specific navigation and demo flows work; `DemoNotice` is visible.
- **Evidence:** Vitest, production build, and manual Playwright smoke checks for alice/carol.

## 9. References

- ADR 0004 — Monorepo layout with shared API types
- ADR 0010 — Frontend authorization contract and route guards
- `frontend/src/data/demo.ts`

## 10. Review Trigger

Reopen this decision when a backend endpoint for parts, inventory, sales invoices, finance
approval, or user-role listing is implemented, or when more than one page needs the same
demo entity mutation to stay consistent.

## 11. Amendments / Updates [2026-12-28 / #243]

The parts item-master API (`/api/parts/`) now exists with SKU, barcode, primary unit-of-measure,
validation, and RBAC. The parts/inventory demo forms and tables were extended with matching
SKU/barcode/UoM fields and UoM options so the UI contract stays reviewable. Replacing the local
demo catalog state with live API calls remains a separate frontend integration slice; sales and
finance screens remain demo-first.
