# NetPulse Security Assessment

Scope: the Hands-on 7 FastAPI/SQLAlchemy/SQLite API and React frontend after Hands-on 9 Prompts 1–3. This is a code, isolated-test, and limited local-browser review, not a penetration test or deployment audit.

| Area | Finding | Evidence and scope |
| --- | --- | --- |
| Authentication | **Implemented for protected API routes** | `/auth/login` verifies Argon2 hashes and issues 30-minute HS256 tokens. Protected routes require `sub`, `iat`, and `exp`, then look up the active user in SQLite. Unknown usernames use a dummy Argon2 verification; malformed stored hashes fail safely. |
| Authorization | **Implemented** | Viewer and Admin roles are read from the database on every request. Authenticated users can read device, alert, and analytics data; only Admin can register devices or change status. |
| Input validation | **Already protected** | Pydantic constrains device type/status, IPv4, names, login fields, and pagination. Device creation forbids extra fields; search is limited to 100 characters. Invalid login bodies receive a generic 422 without echoing credentials. |
| SQL injection | **Already protected in reviewed repository paths** | Queries use SQLAlchemy `select`, expressions, and bound parameters; search uses SQLAlchemy `contains` with wildcard escaping. No user-derived SQL strings were found in the repository paths reviewed. |
| XSS | **Already protected in reviewed React paths** | API values are rendered through normal JSX interpolation, which escapes text. No `dangerouslySetInnerHTML` or application use of `innerHTML` was found in `frontend/src/`. Tokens and credentials are not persisted to browser storage. |
| Error handling | **Protected for expected auth/data errors; deployment review required** | Invalid credentials/tokens return the same 401 with `WWW-Authenticate: Bearer`; insufficient role returns 403. Validation returns 422 and device errors map to 404/409. Unexpected errors return a generic 500 body while the request middleware records a sanitized stack trace. |
| Secrets | **Protected locally; production review required** | A missing local JWT secret is generated from a cryptographically secure random source and stored in ignored `.env` with owner-only permissions. There is no hardcoded signing-key fallback. Use managed secret storage in deployment. |
| Logging | **Protected with a documented limitation** | Structured logs include request IDs and redact listed top-level sensitive keys. Login code does not log passwords, hashes, or tokens. Nested values are not redacted, and Uvicorn may emit separate access/error logs. |
| CORS | **Restricted for local development; production review required** | Only `http://localhost:5173` and `http://127.0.0.1:5173` are allowed by default. Origins are configurable; credentials are disabled and methods/headers are limited to current API needs. |
| Security headers | **Implemented** | Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`. |

## Route Matrix

| Operation | No token | Viewer | Admin |
| --- | --- | --- | --- |
| Health, login, local docs | Allowed | Allowed | Allowed |
| Device, alert, analytics reads and `/auth/me` | 401 | Allowed | Allowed |
| Register device / update status | 401 | 403 | Allowed |

The probe endpoint only simulates reachability after checking that the device exists; it does not change device status or create alerts.

## Remaining Limitations

- Local development uses HTTP; production must use HTTPS and deployment-managed secrets.
- No MFA, refresh tokens, token revocation, password reset, or production rate limiting.
- Browser checks verified both seeded accounts, dashboard reads, Admin write controls, Viewer read-only controls, logout, refresh-to-login, and a 390px mobile viewport without page overflow. Browser localStorage and sessionStorage remained empty.
- Public docs and health routes remain public by design for this lab.

## Verification

- Baseline: 77 backend tests passed; one existing Starlette/httpx deprecation warning; React build passed.
- Seed idempotency, existing-account preservation, role creation, and password checks pass against temporary SQLite databases. Live seed results: first run created 2 and skipped 0; second run created 0 and skipped 2.
- Current: 108 backend tests passed with the same warning; `npm run build` passed. Both live logins returned 200 with safe profiles, missing/invalid tokens returned 401, and a Viewer write returned 403. Admin writes were tested only in an isolated database.
- Persistent SQLite counts remained 20 devices and 8 alerts; the users table contains 2 active demo accounts.
- JWT/model/auth integration tests use temporary SQLite databases; no production user records were added by tests.
- No penetration test, production configuration review, or deployment audit was performed.