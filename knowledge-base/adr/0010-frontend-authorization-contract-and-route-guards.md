# ADR 0010 — Frontend Authorization Contract, Permission Hook, and Route Guards

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decision owner:** Fullstack Engineer (mamad)
- **Scope:** Frontend (`frontend/src`), Shared types (`packages/api-types`), Backend (`backend/app/accounts/views.py`)
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/95
- **Supersedes:** —

---

## 1. Context

Issue #95 addresses alignment between the backend RBAC enforcement engine (`PermissionEnforcementService`, established in ADR 0009) and the user interface. 

Currently:
1. `GET /api/me` returns identity attributes (`id`, `username`, `email`, `role`, `domain`, `is_superuser`), but omits granular permissions.
2. The frontend router (`frontend/src/lib/router.ts`) and navigation components have no standardized, reactive way to guard routes or conditionally render action buttons based on capabilities rather than broad roles.
3. Hardcoding role strings (`role === 'admin'`) in frontend components couples the UI tightly to role definitions, bypassing dynamic permissions assigned in the database.

## 2. Decision Drivers

- **Defense in Depth:** The UI must reflect user privileges gracefully (hiding unavailable links/actions and preventing navigation to forbidden screens), while the backend remains the strict authoritative enforcement layer.
- **Network Efficiency:** Avoid cascading requests (waterfalls) during initial application bootstrap and authentication verification.
- **Consistency with ADR 0009:** Leverage existing cached permissions (`PermissionEnforcementService.get_user_permissions`) without duplicating queries or violating invalidation rules.
- **Developer Experience:** Provide an intuitive, composable API for React developers (`usePermission` hook, `<PermissionGate />` component, and route metadata flags).

## 3. Considered Options

1. **Option 1 (Chosen): Embed permissions in `GET /api/me` and `UserDto`:**
   - Query user permissions via `PermissionEnforcementService` on `/api/me` requests.
   - Extend `UserDto` in `packages/api-types` to include `permissions: string[]`.
   - Propagate permissions through the existing React `AuthContext`.
2. **Option 2: Dedicated Permissions Endpoint (`GET /api/me/permissions`):**
   - Fetch permissions separately after user identity resolution.
   - Rejected: Introduces network latency waterfalls and layout shifts during initial page load.
3. **Option 3: JWT Access Token Claims:**
   - Embed permission arrays into JWT payload during login/refresh.
   - Rejected: Violates instant permission revocation (ADR 0009 D3), inflates HTTP header sizes, and leaves UI stale until token expiration.

## 4. Decision

We choose **Option 1**:
1. **API Contract:** Update `GET /api/me` to include `permissions: string[]`, populated by `PermissionEnforcementService.get_user_permissions(request.user)`.
2. **Type Definition:** Update `UserDto` in `packages/api-types/src/index.ts` with `permissions: string[]`.
3. **Frontend Utilities:**
   - Expose `usePermission(requiredPermission: string | string[])` hook from `AuthContext`.
   - Implement `<PermissionGate permission="..." fallback={...}>` for declarative UI gating.
   - Add permission requirements to routes in `frontend/src/lib/router.ts` with automatic redirection to an unauthorized view if permissions are missing.

## 5. Consequences

### Positive
- Single network roundtrip loads all authentication and authorization context on startup.
- Full parity with backend cached RBAC permissions.
- Decouples UI components from specific role names.

### Negative / Trade-offs
- Slight increase in `/api/me` payload size (negligible for typical ERP capability lists).
- Frontend UI guards do not replace backend security; all endpoints must continue enforcing permissions via `PermissionEnforcementService`.

## 6. Amendments / Updates — Issue #91 (2026-12-19)

The end-to-end authentication work in Issue #91 makes the following session
behavior explicit and testable:

1. A successful login navigates to `/dashboard`.
2. An anonymous session is redirected to `/login`, regardless of the requested
   route.
3. An API request that receives `401` triggers exactly one refresh attempt.
   Concurrent requests share the same refresh promise.
4. A successful refresh persists the rotated refresh token before retrying the
   original request.
5. If refresh fails, the in-memory access token and stored refresh token are
   cleared, and the user is redirected to `/login`.

These behaviors refine the existing authorization contract and do not replace
backend permission enforcement.

## 7. Amendments / Updates — Issue #147 (2026-12-20)

Refresh-token handling is updated for the `HttpOnly` cookie migration:

1. A successful login stores only the access token in memory; the refresh token
   is set by the backend as an `HttpOnly` cookie.
2. A successful refresh reads the rotated token from `Set-Cookie`, not from the
   response body, and updates only the in-memory access token.
3. Refresh and logout requests use `credentials: "include"`.
4. The frontend no longer writes refresh tokens to `localStorage` or
   `sessionStorage`; failed refresh clears only in-memory state and redirects to
   `/login`.
5. Logout calls `DELETE /api/auth/refresh` so the server can clear the cookie and
   blacklist the refresh token.

## 8. Amendments / Updates — Issue #148 (2026-12-21)

The frontend cookie migration is completed as follows:

1. `httpRequest` defaults `credentials: "include"` for `/auth/login` and
   `/auth/refresh`, while other endpoints remain `same-origin` unless explicitly
   overridden by the caller.
2. A terminal `401` (refresh failure or a `401` after the single retry) clears
   the in-memory access token and calls `DELETE /api/auth/refresh` so the server
   expires the `HttpOnly` cookie.
3. The unused `tokenStorage` helper and the `refresh` field in
   `TokenResponseDto` are removed; only the short-lived access token remains in
   frontend memory.
