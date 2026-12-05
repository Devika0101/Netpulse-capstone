# NetPulse Evidence Index

Evidence files are stored in the repository's top-level `evidence/` folder. This index is in `readmes/` with the detailed project guides.

## Hands-on 9: Authentication

- `evidence/NetPulse-HandsOn9-Login.png`: actual React login screen, captured without credentials.
- `evidence/NetPulse-HandsOn9-Admin.png`: authenticated Admin dashboard with write controls.
- `evidence/NetPulse-HandsOn9-Viewer.png`: authenticated Viewer dashboard without write controls.
- `evidence/NetPulse-HandsOn9-Evidence.pdf`: consolidated screenshots and recorded seed, authorization, test, and build results.

## Hands-on 8: Django

- `evidence/NetPulse-HandsOn8-Django-Evidence.pdf`: Django Admin Devices/Add form, dashboard totals, inventory search and filters, seed outputs, and test results.

## Hands-on 7

- `evidence/NetPulse-HandsOn-7-Evidence.pdf`: Swagger analytics response, React dashboard, test/build results, and idempotent demo-alert verification.
- `evidence/step7-dashboard-analytics.png`: dashboard with device distribution, repeated alert device, and latest alerts.
- `evidence/step7-swagger-analytics.png`: live `GET /analytics/devices` response.
- `evidence/step7-pytest-results.png`: complete backend test result.
- `evidence/step7-build-results.png`: frontend production build and lint result.
- `evidence/step7-seed-repeatability.png`: first and repeated seed output with marker-only cleanup instructions.

Keep database backups outside the repository. Run `python scripts/seed_demo_alerts.py --cleanup` from `capstones/netpulse-fastapi/` to remove only marked demo alerts.

Hands-on 7 validation: 77 backend tests passed; the React production build and lint passed; SQLite `integrity_check` returned `ok`. The existing Starlette/httpx deprecation warning remains.

## Screenshots

- `evidence/dashboard-desktop.png`: populated inventory dashboard at desktop width.
- `evidence/dashboard-mobile.png`: responsive dashboard at mobile width.
- `evidence/api-docs.png`: FastAPI Swagger documentation.
- `evidence/devices-list.png`: `GET /devices` JSON response.
- `evidence/devices-offline-filter.png`: `GET /devices?status=offline` JSON response.

## Verification

- Seed run 1: inserted 15 devices, skipped 0.
- Seed run 2: inserted 0 devices, skipped 15.
- Persisted inventory after seeding: 20 total, 12 online, 8 offline.
- `python -m pytest -q`: 70 passed; one existing Starlette/httpx deprecation warning.
- `npm run build`: passed.
- `npm run lint`: passed.
- Browser verification: dashboard displayed all 20 devices and matching summary counts. API ran on port 8001 because another Uvicorn service occupied port 8000; the Vite proxy defaults to port 8000 and supports `NETPULSE_API_TARGET` for overrides.
