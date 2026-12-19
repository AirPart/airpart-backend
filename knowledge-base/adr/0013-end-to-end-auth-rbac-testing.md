# ADR 0013 — End-to-End Authentication and RBAC Testing Strategy

- **Status:** Accepted
- **Date:** 2026-12-19
- **Decision owner:** Fullstack Engineering
- **Scope:** Backend API tests, frontend browser tests, CI workflows
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/91
- **Supersedes:** —

---

## 1. Context

Issue #91 requires proof that authentication and authorization work through the
complete system, not only in isolated units:

1. Login followed by an authorized API call must return `200`.
2. A user without the required permission must receive `403`.
3. An expired or invalid access token must receive `401`.
4. Browser tests must cover login, the `/dashboard` landing page, permission-gated
   controls, and expired-session refresh/redirect behavior.
5. The checks must run automatically for every pull request and block merging.

The backend already has Django/DRF integration tests and the frontend has Vitest
and React Testing Library component tests. Neither layer proves that the real
browser, the real HTTP API, JWT refresh rotation, and the RBAC policy files work
together.

## 2. Decision Drivers

| #   | Driver | Weight | Why it matters |
| --- | ------ | ------ | -------------- |
| D1  | Real browser-to-API coverage | 5 | Issue #91 requires full-stack synchronization and user-visible behavior. |
| D2  | Deterministic, self-contained fixtures | 5 | Tests must not depend on local DBs or manually created users. |
| D3  | CI reliability and debugging | 4 | PR checks must be stable, readable, and produce useful failure artifacts. |
| D4  | Alignment with existing tooling | 3 | The frontend is Vite/TypeScript; avoid a second build system. |
| D5  | Local developer experience | 3 | One command should start the API, seed data, start the UI, and run the tests. |

## 3. Options Considered

### Option A — Playwright with a real Django server

- **Strengths:** First-class Chromium/Firefox/WebKit support, automatic waiting,
  network inspection, trace viewer, and a single configuration for local and CI.
  It can start both the Vite dev server and the Django API through `webServer`.
- **Weaknesses:** Adds a Node dependency and a browser download in CI.
- **Official documentation:** https://playwright.dev/docs/intro

### Option B — Cypress with a real Django server

- **Strengths:** Mature interactive runner and strong time-travel debugging.
- **Weaknesses:** Additional runtime process, different execution model from the
  existing Vite/Vitest workspace, and heavier CI browser setup for this small suite.
- **Official documentation:** https://docs.cypress.io/

### Option C — API-only tests plus mocked browser tests

- **Strengths:** Fastest and smallest dependency footprint.
- **Weaknesses:** Does not prove the real login form, real refresh flow, or the
  actual browser-to-backend contract. Mocked browser tests can pass while the
  integrated system is broken, so this fails the full-stack acceptance criteria.
- **Official documentation:** Not applicable; this option does not add a browser runner.

## 4. Comparison

Scores use a 1–5 scale and show the weighted result.

| Criterion | Weight | A — Playwright | B — Cypress | C — API + mocks |
| --- | ---: | ---: | ---: | ---: |
| D1: Real browser-to-API coverage | 5 | 5 × 5 = 25 | 5 × 5 = 25 | 2 × 5 = 10 |
| D2: Deterministic fixtures | 5 | 5 × 5 = 25 | 4 × 5 = 20 | 3 × 5 = 15 |
| D3: CI reliability and debugging | 4 | 5 × 4 = 20 | 4 × 4 = 16 | 3 × 4 = 12 |
| D4: Alignment with existing tooling | 3 | 4 × 3 = 12 | 3 × 3 = 9 | 5 × 3 = 15 |
| D5: Local developer experience | 3 | 4 × 3 = 12 | 4 × 3 = 12 | 2 × 3 = 6 |
| **Weighted total** | | **94** | **82** | **58** |

## 5. Decision

Adopt **Option A: Playwright** for browser-level end-to-end tests, backed by
Django API-level tests and GitHub Actions.

1. Add Playwright to the frontend workspace with tests in `frontend/e2e/`.
2. Start the real Django API and Vite dev server through Playwright `webServer`.
3. Use a dedicated `backend/e2e.sqlite3` database, created and seeded on every
   run by `migrate`, `seed_demo`, and `seed_authz`; never reuse a developer DB.
4. Add API-level `live_server` tests for login, authorized `200`, forbidden
   `403`, and invalid/expired-token `401` behavior.
5. Run backend tests, frontend type-check/tests/build, and Playwright E2E in a
   GitHub Actions workflow triggered on every pull request.
6. Treat the CI jobs as required status checks in the repository branch
   protection or ruleset configuration.

## 6. Consequences

### Positive

- The same HTTP API and JWT lifecycle used in production are exercised in tests.
- Seeded fixtures make runs reproducible locally and in CI.
- Playwright traces and screenshots make failures diagnosable.

### Negative / Risks

- CI installs a browser and runs two servers, increasing job duration.
- Browser tests are slower and can be flaky if timing is handled with fixed sleeps.

### Mitigations

- Use Playwright's auto-waiting and web-first assertions instead of sleeps.
- Run the browser suite with one worker to avoid login-throttle interference.
- Keep the E2E database disposable and regenerate it for every run.

## 7. Rejected Options

| Option | Reason for rejection |
| --- | --- |
| Option B — Cypress | Scored 82/94. It duplicates the Vite runner without a decisive advantage. |
| Option C — API + mocks | Scored 58/94. It fails D1 and cannot prove real login/refresh behavior. |

## 8. Proof of Concept / Validation

- **Branch:** `91-test/e2e-login-rbac-flow`
- **Scope of the PoC:** API live-server tests, Playwright login/dashboard test,
  permission-gated control test, expired-session redirect test, and CI workflow.
- **Acceptance criteria:** All tests pass locally and in CI; the frontend
  type-check, unit tests, and production build pass.
- **Evidence:** Local test output and the pull-request CI run.

## 9. References

- Playwright: https://playwright.dev/docs/intro
- Cypress: https://docs.cypress.io/
- Django `live_server` testing: https://pytest-django.readthedocs.io/en/latest/helpers.html
- GitHub Actions: https://docs.github.com/en/actions

## 10. Review Trigger

Reopen this decision if the browser suite regularly exceeds ten minutes, if
Playwright cannot run reliably on the project's CI runners, or if a second
browser-based test framework is introduced for overlapping coverage.
