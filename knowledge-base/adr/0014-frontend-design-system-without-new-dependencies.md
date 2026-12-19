# ADR 0014 — Frontend Design System Without New Runtime Dependencies

- **Status:** Accepted
- **Date:** 2026-12-19
- **Decision owner:** Frontend Team
- **Scope:** `frontend/` presentation layer, routing, forms, and UI primitives
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/177
- **Supersedes:** —

---

## 1. Context

The existing frontend already ships a small custom client router, an API client with token
refresh, an auth context, permission guards, and Vitest/React Testing Library coverage. The
ERP workspace needs a much larger UI surface (RTL shell, navigation, modals, toasts, tables,
filters, and forms) while remaining easy to review in micro-PRs and cheap to test.

The project has no UI component library, no utility-CSS pipeline, and no query-state library.
Adding a full stack at once would expand the dependency surface, require test setup changes,
and create large review diffs that conflict with the three-file micro-PR rule.

## 2. Decision Drivers

| # | Driver | Weight | Why it matters |
| --- | --- | --- | --- |
| D1 | Preserve existing routing/auth tests | 5 | Guards and redirects are already covered by unit and E2E tests. |
| D2 | Small, reviewable micro-PRs | 4 | CONTRIBUTING.md caps each PR at three non-lock files. |
| D3 | Consistent Persian RTL visual system | 4 | The ERP needs reusable tokens, layout, and components. |
| D4 | Low dependency and bundle risk | 4 | Avoid new supply-chain and upgrade obligations for Release 1. |
| D5 | Future migration path | 3 | The presentation layer should be replaceable without touching auth logic. |

## 3. Options Considered

### Option A — Tailwind CSS + Radix UI + React Hook Form + Zod

- **Strengths:** Mature component primitives, accessible overlays, schema validation, utility styling.
- **Weaknesses:** Several new dependencies and build/test configuration changes; large initial diff.
- **Official documentation:** <https://tailwindcss.com/docs>, <https://www.radix-ui.com/>

### Option B — React Router + TanStack Query + React Hook Form + Zod

- **Strengths:** Standard routing, request caching, and form validation patterns.
- **Weaknesses:** Replaces the existing custom router/API flow; higher migration risk for auth guards.
- **Official documentation:** <https://reactrouter.com/>, <https://tanstack.com/query/latest>

### Option C — Existing router/client + tokenized plain CSS primitives

- **Strengths:** Zero new dependencies; preserves auth tests; small cohesive files; CSS is split by domain.
- **Weaknesses:** More hand-written CSS; accessibility behavior for modals/toasts must be maintained locally.
- **Official documentation:** <https://react.dev/>

## 4. Comparison

| Criterion | Weight | A | B | C |
| --- | --- | --- | --- | --- |
| Preserve existing tests (D1) | 5 | 3 | 2 | 5 |
| Micro-PR friendliness (D2) | 4 | 2 | 2 | 5 |
| Visual consistency (D3) | 4 | 5 | 4 | 4 |
| Low dependency risk (D4) | 4 | 2 | 2 | 5 |
| Migration path (D5) | 3 | 4 | 4 | 3 |
| **Weighted total** | | **60** | **51** | **89** |

Scores: 1 (poor) to 5 (excellent), weighted by driver importance.

## 5. Decision

Adopt Option C: keep the existing router, API client, and auth/permission contracts, and build
the ERP UI with a tokenized pure-CSS design system and small React primitives.

1. Shared visual tokens live in `frontend/src/styles/tokens.css` with component, layout, page,
   and responsive styles split into files under 400 lines.
2. Reusable primitives (`Modal`, `Toast`, `Badge`, `StatCard`, `PageHeader`, `Feedback`) stay
   presentation-only and are composed by feature pages.
3. Auth, routing, and request behavior remain owned by the existing modules; no dependency is
   added to `frontend/package.json` for this ERP slice.
4. If a component library is adopted later, it must migrate page-by-page behind the existing
   primitive interfaces.

## 6. Consequences

### Positive

- The dashboard, forms, and guards stay covered by the existing tests without bootstrap churn.
- Each PR can add one dependency-ordered slice of at most three files.
- CSS is modular and can be reviewed by domain (tokens, layout, dashboard, operations, admin).

### Negative / Risks

- Modal focus trapping and style maintenance are our responsibility.
- Hand-written CSS can drift if tokens are bypassed with inline values.

### Mitigations

- `Modal` handles Escape/backdrop close and aria attributes; every page uses shared primitives.
- Reviewers check that new styles reference tokens and keep files under 400 lines / 120 chars.

## 7. Rejected Options

| Option | Reason for rejection |
| --- | --- |
| Option A | Failed micro-PR friendliness and low-dependency-risk criteria at Release 1 scale. |
| Option B | Replacing the router/client risked regressing existing auth redirect and refresh tests. |

## 8. Proof of Concept / Validation

- **Branch:** `177-feat/erp-shell-integration` (final stacked branch)
- **Scope of the PoC:** Full ERP UI slices added through the micro-PR stack.
- **Acceptance criteria:** `npm run typecheck`, Vitest, production build, and Playwright pass.
- **Evidence:** Local checks and `act` workflow runs recorded on the PR stack.

## 9. References

- CONTRIBUTING.md micro-PR and style limits
- ADR 0004 — Monorepo layout with shared API types
- ADR 0010 — Frontend authorization contract and route guards

## 10. Review Trigger

Reopen this decision if either (a) more than one feature requires a complex data-table or
form abstraction beyond the current primitives, or (b) accessibility defects in Modal/Toast
require a third-party primitive library.
