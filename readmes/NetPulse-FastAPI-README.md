# NetPulse FastAPI and React (Hands-on 7)

Project code is in `capstones/netpulse-fastapi/`. From the repository root, enter that folder before running the commands below.

## Run

From `capstones/netpulse-fastapi/`, create and activate a virtual environment, install dependencies, and start Uvicorn:

```bash
cd capstones/netpulse-fastapi
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`, with interactive documentation at `http://127.0.0.1:8000/docs`. Device and alert records are persisted in `netpulse.db` in the working directory. Creating a device assigns a numeric `device_id`, which is returned in the response.

## Dashboard

Start the API in a terminal from the project directory, then start the React dashboard in another terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Vite serves the dashboard at the local URL it prints (normally `http://localhost:5173`). Requests to `/devices` are proxied to the API at `http://127.0.0.1:8000`. If the API must use another port, set `NETPULSE_API_TARGET` when starting Vite, for example `NETPULSE_API_TARGET=http://127.0.0.1:8001 npm run dev -- --port 5174`.

Run the tests with:

```bash
python -m pytest -q
```

## Analytics and Demo Alerts

`GET /analytics/devices` returns overall device and alert totals, online/offline
counts by device type, alert counts for every device, repeated-alert devices,
and the ten most recent alerts. Alert analytics joins on the existing
`alerts.device_id` and `devices.device_id` columns; devices without alerts are
included with a zero count.

Before adding the clearly marked Hands-on 7 demo alerts, back up `netpulse.db`
outside the source archive. From `capstones/netpulse-fastapi/`, seed the four repeatable demo alerts with:

```bash
python scripts/seed_demo_alerts.py
```

The seed skips existing `[DEMO-HO7-*]` markers and does not change device rows.
To remove only those marked demo alerts:

```bash
python scripts/seed_demo_alerts.py --cleanup
```

The cleanup leaves unmarked learner alerts and all device records untouched.

## Authentication and Permissions

The API uses Argon2id password hashes and 30-minute HS256 bearer tokens. Password hashing is one-way verification storage; JWT signing uses a secret to verify token integrity and does not encrypt token claims. The profile response never includes `hashed_password`.

| Route | Access |
| --- | --- |
| `GET /health`, `POST /auth/login`, `/docs`, `/openapi.json` | Public |
| `GET /auth/me`, device/alert/analytics reads | Active Viewer or Admin token |
| `POST /devices`, `PATCH /devices/{device_id}/status` | Admin token only |

Invalid credentials or bearer tokens return 401 with a generic message and `WWW-Authenticate: Bearer`; a Viewer attempting a write receives 403. Roles and active status are looked up in SQLite on each request, so role changes and deactivation apply to existing tokens.

On first startup without `JWT_SECRET_KEY`, the app generates a random local secret and stores it in the ignored `.env` file with owner-only permissions. `.env.example` contains placeholders only. `CORS_ALLOWED_ORIGINS` defaults to the Vite development origins `http://localhost:5173` and `http://127.0.0.1:5173`; override it with a comma-separated origin list for another local setup. CORS credentials are disabled.

The React login flow calls `POST /auth/login`, then loads `GET /auth/me` before mounting the dashboard. The bearer token and profile live in memory only; refresh requires signing in again. Logout clears the auth state and unmounts dashboard data requests. The API client sends the bearer token only to its configured API origin. A 401 returns to login, while a 403 keeps the session and displays a permission error. Admins see Add Device and status controls; Viewers retain read-only inventory, alerts, analytics, search, and filters. FastAPI remains the authorization boundary.

`VITE_API_BASE_URL` may be set to an API origin for direct requests; otherwise Vite proxies `/auth`, `/devices`, and `/analytics` to `NETPULSE_API_TARGET`. See [`capstones/netpulse-fastapi/SECURITY_ASSESSMENT.md`](../capstones/netpulse-fastapi/SECURITY_ASSESSMENT.md) for verified controls, browser results, and remaining limitations.

## Demo Users

In `capstones/netpulse-fastapi/.env`, privately set `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` to different passwords of 12 to 256 characters. Do not share them in chat or commit the file. Preserve the existing `JWT_SECRET_KEY`; do not replace the file with `.env.example`.

From `capstones/netpulse-fastapi/`, run:

```bash
python -m scripts.seed_users
python -m scripts.seed_users
```

The command creates `demo_admin` (Admin) and `demo_viewer` (Viewer) only when their usernames are absent. Existing accounts are skipped without changing their role, status, or password; a collision may therefore require separate investigation. On an empty users table the runs report `Created: 2; existing: 0`, then `Created: 0; existing: 2`. The command does not change devices or alerts. Verify live login and role controls after setting your own passwords and seeding.

In the current local verification, both demo accounts logged in successfully, the Viewer write returned 403, and missing/invalid tokens returned 401. Admin writes were exercised against a temporary test database. The live inventory remained at 20 devices and 8 alerts, with 2 active demo users.

## Logging

Application events are JSON objects. For example:

```json
{"event":"device_status_changed","level":"info","timestamp":"2026-11-30T10:25:38Z","request_id":"lab-trace-401","device_id":5}
```

`request_id` correlates events for an HTTP request; the middleware accepts a safe `X-Request-ID` or generates one, and returns it in the response header. `device_id` identifies a persisted device and is independent of the request. Reusing a request ID across requests groups their events together.

INFO records successful operations and request completion. WARNING records handled device errors such as missing or duplicate IDs. ERROR records unexpected exceptions with a sanitized stack trace. Completion events include the method, route template or path without the query string, status code, and elapsed time in milliseconds.

Do not log request bodies, passwords, tokens, personal data, connection URLs, or nested sensitive structures. Redaction of top-level `password`, `token`, `api_key`, `authorization`, and `secret` fields is a last-resort safety net, not a substitute for safe logging; nested values are not redacted. Uvicorn may separately log access URLs or full tracebacks for re-raised exceptions, so avoid putting secrets in URLs or exception messages.

## Runtime

Uvicorn is the ASGI server, and FastAPI is the ASGI application. ASGI supports async endpoints such as the simulated probe. The probe performs a synchronous SQLAlchemy lookup before awaiting its simulation, which can block the event loop; this is a small-lab trade-off. In production, use a synchronous `def` route for synchronous database work or an async database driver. Older WSGI interfaces are synchronous and do not provide the same native async request handling.