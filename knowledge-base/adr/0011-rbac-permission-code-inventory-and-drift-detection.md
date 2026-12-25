# ADR 0011 — Establish Canonical RBAC Permission Inventory, Shared Types, and Automated Drift Detection

- **Status:** Accepted
- **Date:** 2026-12-15
- **Decision owner:** Fullstack Engineer (mamad)
- **Scope:** Backend (`backend/app/authz`), Shared Types (`packages/api-types`), Documentation (`knowledge-base/rbac-matrix.md`), CI/Test Suite (`backend/app/tests/`)
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/96
- **Supersedes:** —

---

## 1. Context

The AirPart aviation ERP enforces fine-grained role-based access control via string codes (e.g., `parts:view`, `parts:create`, `invoices:approve`) across both backend views (`HasPermissionCode`, `@require_permission` established in ADR 0009) and frontend routing/navigation (`usePermission`, `<PermissionGate />` established in ADR 0010).

Currently, three distinct drift vulnerabilities exist in the system:
1. **Frontend Type Blindness:** In `packages/api-types/src/index.ts`, `UserDto.permissions` is typed as an unconstrained `string[]`. Frontend developers have no autocomplete and get no compile-time error if they mistype a permission code (e.g., querying `parts:read` instead of `parts:view`).
2. **Backend Guard Drift:** Endpoints can declare arbitrary string codes in `required_permission` without validating whether that code exists in any database seed, authorization catalog, or audit log.
3. **Audit Matrix Desynchronization:** Civil aviation parts compliance (FAA/EASA/CAO traceability) requires an explicit, audited matrix mapping human roles to system permissions. The documentation (`knowledge-base/rbac-matrix.md`) currently drifts out of sync whenever code changes without automated cross-checks.

## 2. Decision Drivers

| #   | Driver | Weight | Why it matters |
| --- | ------ | ------ | -------------- |
| D1  | Single Source of Truth (SSOT) | 5 | In an aviation ERP, permission codes must be canonical. Redundant, unsynchronized definitions lead to privilege escalation or silent authorization failure. |
| D2  | Compile-time Type Safety | 4 | Frontend capability checks (`usePermission`) and backend decorators must catch typos at compile time or during linting before reaching production. |
| D3  | Monorepo DX & Low Tooling Friction | 3 | Developers must not face complex external code-generation toolchains across Python and Node.js for routine permission additions. |
| D4  | Automated Drift Guardrails in CI | 5 | The CI suite must fail deterministically if backend definitions, frontend types, and markdown compliance matrices do not match 100%. |
| D5  | Auditability & Compliance Traceability | 4 | Role-to-permission mappings must remain documented in human-readable Markdown to satisfy aviation safety and audit standards. |

## 3. Options Considered

### Option A — JSON/YAML Schema Contract-First Generator

Maintain a centralized `rbac-schema.json` (or YAML) in the repository root. Run a code generation script (e.g., `quicktype` or custom generator) during builds to generate Python Enums (`backend/app/authz/constants.py`) and TypeScript union types (`packages/api-types/src/permissions.ts`), and generate the Markdown matrix.

- **Strengths:** Language-agnostic source of truth; absolute parity generated from a single neutral data file.
- **Weaknesses:** Introduces external build-time dependencies and orchestration overhead in monorepo workflows; schema changes require build tool execution before backend or frontend IDEs can resolve types.
- **Official documentation:** https://json-schema.org/

### Option B — Backend Python Canonical Inventory as Source of Truth (Selected)

Maintain canonical permission codes and metadata in `backend/app/authz/constants.py` as typed data structures (Python `Enum` / dataclass catalog). Provide an explicit exporter/sync script to mirror the types into `packages/api-types/src/permissions.ts` (or maintain a parallel declaration), and enforce zero-drift through automated unit tests (`backend/app/tests/test_rbac_drift.py`) comparing Python constants, TypeScript AST/regex, and `knowledge-base/rbac-matrix.md`.

- **Strengths:** Zero extra build pipeline dependencies; native Python IDE autocompletion for backend engineers; instantaneous verification in `pytest` and CI; directly imports into Django migrations, serializers, and seed fixtures.
- **Weaknesses:** Requires either running a sync helper or manually declaring TypeScript types and letting CI prevent merging if drifted.
- **Official documentation:** https://docs.python.org/3/library/enum.html

### Option C — OpenAPI / DRF-Spectacular Schema Derivation

Expose permission codes as an OpenAPI schema component enum via `drf-spectacular`, and generate TypeScript types using `openapi-typescript` on the frontend side.

- **Strengths:** Reuses existing OpenAPI infrastructure without adding custom validation scripts.
- **Weaknesses:** OpenAPI does not natively represent backend permission catalogs independently of request/response DTOs; fails to address markdown documentation drift; fragile contract for fine-grained capability checks.
- **Official documentation:** https://drf-spectacular.readthedocs.io/

## 4. Comparison

Scoring scale: 1 (Poor) to 5 (Excellent).

| Criterion | Weight | Option A (JSON/YAML Contract) | Option B (Backend Python SSOT) | Option C (OpenAPI Derivation) |
| :--- | :---: | :---: | :---: | :---: |
| D1: Single Source of Truth | 5 | 5 (25) | 5 (25) | 3 (15) |
| D2: Compile-time Type Safety | 4 | 5 (20) | 5 (20) | 4 (16) |
| D3: Monorepo DX & Low Friction | 3 | 2 (6) | 4 (12) | 3 (9) |
| D4: Automated Drift Detection | 5 | 4 (20) | 5 (25) | 2 (10) |
| D5: Auditability & Traceability | 4 | 4 (16) | 4 (16) | 2 (8) |
| **Weighted total** | | **87 / 105** | **98 / 105** | **58 / 105** |

*Working:*
- Option A: (5×5) + (4×5) + (3×2) + (5×4) + (4×4) = 25 + 20 + 6 + 20 + 16 = 87
- Option B: (5×5) + (4×5) + (3×4) + (5×5) + (4×4) = 25 + 20 + 12 + 25 + 16 = 98
- Option C: (5×3) + (4×4) + (3×3) + (5×2) + (4×2) = 15 + 16 + 9 + 10 + 8 = 58

## 5. Decision

We choose **Option B: Backend Python Canonical Inventory as Source of Truth**.

Concrete architecture implementation steps:
1. Define a frozen Enum / inventory catalog in `backend/app/authz/constants.py` holding all canonical permission codes, categories, and aviation audit descriptions.
2. Define the corresponding `PermissionCode` TypeScript union type and array in `packages/api-types/src/permissions.ts`, updating `UserDto.permissions` from `string[]` to `PermissionCode[]`.
3. Create `knowledge-base/rbac-matrix.md` detailing the permission inventory, default role mappings, and audit impact.
4. Implement an automated drift suite in `backend/app/tests/test_rbac_drift.py` that parses `backend/app/authz/constants.py`, `packages/api-types/src/permissions.ts`, and `knowledge-base/rbac-matrix.md`, failing any run if a code is present in one place but missing or mismatched in another.

## 6. Consequences

### Positive
- Strict compile-time safety: TypeScript code calling `hasPermission("parts:read")` will fail compilation because only `parts:view` exists in `PermissionCode`.
- Zero backend guard drift: `HasPermissionCode` and `@require_permission` can validate candidate codes directly against the canonical inventory.
- Aviation compliance readiness: Auditors can review `knowledge-base/rbac-matrix.md` with cryptographic certainty that tests prove it matches production code.
- Minimal overhead: No heavy code-generation daemons or foreign compilers injected into local developer loops.

### Negative / Risks
- Introducing a new permission requires updating both the backend inventory and the frontend type declaration (or running the sync script).

### Mitigations
- CI and local `pytest` runs fail immediately with explicit diff instructions whenever a developer updates one side without the other.
- Provide a lightweight synchronization script / test assertion with informative error messages showing exact missing or surplus tokens.

## 7. Rejected Options

| Option | Reason for rejection |
| ------ | -------------------- |
| Option A (JSON/YAML Schema) | Scored 87/105. Failed criterion D3 (Monorepo DX & Low Friction). Adding external schema compilation tools between Python and Node workspaces creates unnecessary tooling complexity for simple permission declarations. |
| Option C (OpenAPI Derivation) | Scored 58/105. Failed criteria D1, D4, and D5. DRF-Spectacular does not offer a first-class paradigm for arbitrary non-serializer capability sets, and cannot guard Markdown audit documentation against drift. |

## 8. Proof of Concept / Validation

- **Branch:** `feature/rbac-permission-inventory`
- **Scope of the PoC:**
  - Create `backend/app/authz/constants.py` with initial permission set (`parts:view`, `parts:create`, etc.).
  - Mirror to `packages/api-types/src/permissions.ts`.
  - Add `knowledge-base/rbac-matrix.md`.
  - Write `backend/app/tests/test_rbac_drift.py` asserting equality across all three sets.
- **Acceptance criteria:**
  - `pytest backend/app/tests/test_rbac_drift.py` passes when all sources match.
  - Test fails with clear diagnostic message when an arbitrary dummy code is introduced to only one source.
- **Evidence:** Automated test execution logs in CI and local test runner output.

## 9. References

- Python Enum documentation: https://docs.python.org/3/library/enum.html
- TypeScript Union Types: https://www.typescriptlang.org/docs/handbook/2/everyday-types.html#union-types
- ADR 0009: RBAC Domain Service Enforcement and Invalidation Caching (`knowledge-base/adr/0009-rbac-service-enforcement-and-caching.md`)
- ADR 0010: Frontend Authorization Contract, Permission Hook, and Route Guards (`knowledge-base/adr/0010-frontend-authorization-contract-and-route-guards.md`)

## 10. Review Trigger

This decision will be reopened if:
1. The permission catalog grows beyond 200 distinct actions, warranting automated AST-based cross-language codegen during Git pre-commit hooks.
2. The team transitions from a monolithic repository to multi-repo microservices, necessitating schema-registry contract versioning.
