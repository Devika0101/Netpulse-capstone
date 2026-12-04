# NetPulse Capstone Portfolio

This repository contains two independent implementations of the NetPulse device-monitoring scenario. Each project has its own code, dependencies, and database; the Django project does not import the FastAPI/React application or its SQLite data.

## Capstones

### Hands-on 7: FastAPI and React

Backend, dashboard, analytics, seed scripts, and tests: [`capstones/netpulse-fastapi/`](capstones/netpulse-fastapi/). Setup and API instructions: [`readmes/NetPulse-FastAPI-README.md`](readmes/NetPulse-FastAPI-README.md).

### Hands-on 8: Django Fundamentals and Admin

Django project, `devices` app, migrations, Admin, templates, seed command, and tests: [`capstones/netpulse-django/`](capstones/netpulse-django/). Django setup, ORM, migrations, MTV flow, and Admin instructions: [`readmes/NetPulse-Django-README.md`](readmes/NetPulse-Django-README.md).

Run the Django project from its folder:

```bash
cd capstones/netpulse-django
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8085
```

The dashboard, inventory, and Admin are available at `/`, `/devices/`, and `/admin/`. Create an Admin account interactively with `python manage.py createsuperuser`; never commit credentials.

## Evidence

Hands-on 8 dashboard, inventory search/filter, Admin CRUD, seed output, and test screenshots/results: [`evidence/NetPulse-HandsOn8-Django-Evidence.pdf`](evidence/NetPulse-HandsOn8-Django-Evidence.pdf).

Earlier capstone screenshots and reports are collected in [`evidence/`](evidence/). Evidence descriptions and validation notes: [`readmes/Evidence-Index.md`](readmes/Evidence-Index.md).

## Repository Layout

```text
capstones/   Application code grouped by capstone
evidence/    Screenshots and evidence PDFs
readmes/     Detailed capstone and evidence guides
README.md    GitHub project index
```

Local virtual environments, SQLite databases, and environment files are excluded by `.gitignore`.# Netpulse API

## Run

From the project directory, create and activate a virtual environment, install dependencies, and start Uvicorn:

```bash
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
outside the source archive. From the project root, seed the four repeatable demo
alerts with:

```bash
python scripts/seed_demo_alerts.py
```

The seed skips existing `[DEMO-HO7-*]` markers and does not change device rows.
To remove only those marked demo alerts:

```bash
python scripts/seed_demo_alerts.py --cleanup
```

The cleanup leaves unmarked learner alerts and all device records untouched.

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