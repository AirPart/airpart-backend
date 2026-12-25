# ADR 0008 — JWT Token Lifecycle, Rotation, and Rate Limiting

- **Status:** Accepted
- **Date:** 2026-12-08
- **Decision owner:** Backend Engineering
- **Scope:** Authentication, Token Service, Rate Limiting
- **Related issue:** https://github.com/AirPart/airpart-backend/issues/92
- **Supersedes:** —

---

## 1. Context

The AirPart ERP system requires an industry-standard, secure backend authentication flow for aviation parts supply-chain personnel. The solution must support credential verification, short-lived access tokens (approx. 15 minutes), long-lived refresh tokens (approx. 7 days), token rotation upon refresh, detection/invalidation of reused refresh tokens, rate limiting against brute-force attacks on login, and total prevention of credential leakage in logs and responses.

## 2. Decision Drivers

| #   | Driver | Weight | Why it matters |
| --- | ------ | ------ | -------------- |
| D1  | Security & Replay Attack Defense | 5 | In aviation supply ERP, token compromise can lead to fraudulent part certification and order manipulation. |
| D2  | Auditability & Invalidation | 4 | Immediate revocation via blacklist ensures compromised sessions can be killed. |
| D3  | Performance & Dev Simplicity | 4 | Must run in development with SQLite/local DB and seamlessly scale to PostgreSQL in production without external runtime bottlenecks. |
| D4  | Contract Alignment | 5 | Must directly satisfy `TokenResponseDto` and `LoginRequestDto` defined in `@airpart/api-types`. |

## 3. Options Considered

### Option A — Django REST Framework SimpleJWT with DB Blacklist & Custom Throttling
Use `djangorestframework-simplejwt` with `rest_framework_simplejwt.token_blacklist`. Customize serializers to enforce uniform generic error messages and exclude sensitive fields. Implement DRF rate throttling targeting IP and username.
- **Strengths:** Mature, battle-tested cryptographic primitives, built-in rotation and blacklisting database tables, minimal boilerplate.
- **Weaknesses:** Requires periodic flushing of expired tokens (`flushexpiredtokens`).
- **Official documentation:** https://django-rest-framework-simplejwt.readthedocs.io/

### Option B — Custom In-House JWT Service with Redis Store
Build a completely hand-rolled JWT issue/rotation service using `PyJWT` with state kept in Redis.
- **Strengths:** Utmost control over payload formatting and telemetry.
- **Weaknesses:** Reinventing cryptographic token lifecycle, hard dependency on Redis in early local development and unit tests.
- **Official documentation:** https://pyjwt.readthedocs.io/

### Option C — Default SimpleJWT Generic Endpoints (Zero Customization)
Wire default simplejwt `TokenObtainPairView` directly in URLs without custom serializers or audit hooks.
- **Strengths:** Minimal code.
- **Weaknesses:** Violates Issue #92 acceptance criteria regarding custom generic errors, tailored throttling keys, and explicit security telemetry.

## 4. Comparison

| Criterion | Weight | Option A (SimpleJWT + Blacklist) | Option B (Custom PyJWT + Redis) | Option C (Default Views) |
| --- | --- | --- | --- | --- |
| D1: Security & Replay Defense | 5 | 5 (25) | 4 (20) | 3 (15) |
| D2: Auditability & Invalidation | 4 | 5 (20) | 4 (16) | 3 (12) |
| D3: Dev Simplicity & Scalability | 4 | 5 (20) | 3 (12) | 5 (20) |
| D4: Contract Alignment | 5 | 5 (25) | 5 (25) | 4 (20) |
| **Weighted total** | | **90** | **73** | **67** |

## 5. Decision

Adopt Option A: SimpleJWT with Token Rotation, Database Blacklist, and Custom Generic Error Serialization.

1. Configure `rest_framework_simplejwt.token_blacklist` in `INSTALLED_APPS`.
2. Set `ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)` and `REFRESH_TOKEN_LIFETIME = timedelta(days=7)` loaded from environment settings with strict defaults.
3. Enable `ROTATE_REFRESH_TOKENS = True` and `BLACKLIST_AFTER_ROTATION = True`.
4. Implement custom serializers ensuring failed authentication yields a generic error message: `"Invalid username or password."`.
5. Enforce 5 requests/minute rate limit on the login endpoint using custom DRF throttle.

## 6. Consequences

### Positive
- Strict token rotation protects against token theft.
- Generic error responses prevent username enumeration.
- Direct adherence to `@airpart/api-types` contracts.

### Negative / Risks
- Blacklist table grows over time.

### Mitigations
- Schedule `python manage.py flushexpiredtokens` in cron or deployment maintenance jobs.

## 7. Rejected Options

| Option | Reason for rejection |
| --- | --- |
| Option B | High complexity and excessive test friction for local developer environments without containerized Redis. |
| Option C | Fails acceptance criteria regarding generic error messages and rate limiting controls. |

## 8. Proof of Concept / Validation

- **Branch:** `92-feat/auth-login-refresh-endpoints`
- **Scope of the PoC:** Endpoints `POST /api/v1/auth/login` and `POST /api/v1/auth/refresh` tested via `pytest`.
- **Acceptance criteria:** All Issue #92 criteria pass, zero password/hash leaks, token reuse triggers invalid token response.
- **Evidence:** Pytest integration test suite passing locally and on CI.

## 9. References
- DRF SimpleJWT Token Blacklist: https://django-rest-framework-simplejwt.readthedocs.io/en/latest/token_blacklist.html
- OWASP Authentication Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html

## 10. Review Trigger
Reopen if authentication volume exceeds 500 auth requests/second where relational database token blacklisting causes I/O bottlenecks, prompting transition to Redis-backed bloom filter/cache revocation.

## 11. Amendments / Updates — Issue #147 (2026-12-20)

Refresh token transport is changed from a JavaScript-readable response body to an
`HttpOnly` cookie to reduce XSS session-hijacking risk:

1. `POST /api/auth/login` sets the refresh token in a cookie with `HttpOnly`,
   `Secure` (disabled in debug/test environments), `SameSite=Lax`, and
   `Path=/api/auth/`. The JSON response contains only `access`.
2. `POST /api/auth/refresh` reads the refresh token from the cookie first, with
   a temporary JSON body fallback for backward compatibility. The rotated refresh
   token is written back via `Set-Cookie`; the JSON response is `{ "access": ... }`.
3. `DELETE /api/auth/refresh` clears the refresh cookie and blacklists the
   presented token to support real logout.
4. The frontend keeps only the access token in memory and sends
   `credentials: "include"` on refresh/logout requests. Refresh tokens are never
   written to `localStorage` or `sessionStorage`.
5. Separate-origin deployments must enable `CORS_ALLOW_CREDENTIALS` and list
   explicit `CORS_ALLOWED_ORIGINS`. The current same-origin proxy topology
   (ADR 0005) does not require CORS changes.
