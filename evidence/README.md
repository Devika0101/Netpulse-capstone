# NetPulse Evidence

## Hands-on 7

- `NetPulse-HandsOn-7-Evidence.pdf`: Swagger analytics response, React dashboard, test/build results, and idempotent demo-alert verification.
- `step7-dashboard-analytics.png`: dashboard with device distribution, repeated alert device, and latest alerts.
- `step7-swagger-analytics.png`: live `GET /analytics/devices` response.
- `step7-pytest-results.png`: complete backend test result.
- `step7-build-results.png`: frontend production build and lint result.
- `step7-seed-repeatability.png`: first and repeated seed output with marker-only cleanup instructions.

The live database backup created before demo-alert seeding is outside this repository at:
`/home/ddumpala615/Desktop/netpulse-backups/Netpulse-before-HO7-demo-alerts-2026-12-03.sqlite3`.
Run `python scripts/seed_demo_alerts.py --cleanup` from the project root to remove only marked demo alerts.

Hands-on 7 validation: 77 backend tests passed; the React production build and lint passed; SQLite `integrity_check` returned `ok`. The existing Starlette/httpx deprecation warning remains.

## Screenshots

- `dashboard-desktop.png`: populated inventory dashboard at desktop width.
- `dashboard-mobile.png`: responsive dashboard at mobile width.
- `api-docs.png`: FastAPI Swagger documentation.
- `devices-list.png`: `GET /devices` JSON response.
- `devices-offline-filter.png`: `GET /devices?status=offline` JSON response.

## Verification

- Seed run 1: inserted 15 devices, skipped 0.
- Seed run 2: inserted 0 devices, skipped 15.
- Persisted inventory after seeding: 20 total, 12 online, 8 offline.
- `python -m pytest -q`: 70 passed; one existing Starlette/httpx deprecation warning.
- `npm run build`: passed.
- `npm run lint`: passed.
- Browser verification: dashboard displayed all 20 devices and matching summary counts. API ran on port 8001 because another Uvicorn service occupied port 8000; the Vite proxy defaults to port 8000 and supports `NETPULSE_API_TARGET` for overrides.
