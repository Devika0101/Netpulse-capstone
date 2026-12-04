# NetPulse Django Capstone

An independent Django implementation of the NetPulse device-monitoring scenario. It uses Django ORM, its own SQLite database, Django Admin, and server-rendered templates. It does not import the FastAPI/React application or its database.

## Setup

The project code is in `capstones/netpulse-django/`. From the repository root, enter that directory before running the setup commands.

Windows PowerShell:

```powershell
cd capstones/netpulse-django
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Linux/macOS:

```sh
cd capstones/netpulse-django
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Apply the schema and create an administrator interactively:

```sh
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

Run the local server, using port 8085 if 8000/8001 is unavailable:

```sh
python manage.py runserver 127.0.0.1:8085
```

Open the dashboard at <http://127.0.0.1:8085/>, inventory at <http://127.0.0.1:8085/devices/>, and Admin at <http://127.0.0.1:8085/admin/>. Do not share or commit administrator credentials. The local database is `db.sqlite3` in the project directory and is ignored by Git.

## Model, ORM, and Admin

`Device` has a unique device ID, name, type (Router/Switch/Server), validated IP address, status (Online/Offline, default Online), location, and creation timestamp. The model's `__str__` displays its ID and name. The Admin changelist supports search by ID/name/IP and filters by type/status; its built-in forms provide CRUD.

The dashboard derives total, online, offline, and distinct-location counts from ORM aggregate queries. Inventory search and type/status filters are applied server-side and never modify records.

Useful shell examples (`python manage.py shell`):

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.ONLINE)
Device.objects.filter(device_type=Device.ROUTER)
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='gateway')
```

ORM calls describe the desired records; Django translates them into parameterized SQL for SQLite and returns model objects or query results. For example, `filter(status=Device.ONLINE)` becomes a SQL `WHERE` condition.

## Migrations and Checks

```sh
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test devices
```

Migrations are versioned schema changes. `makemigrations` creates migration files from model changes; `migrate` applies them to this project's SQLite database.

## Seed Demonstration Devices

```sh
python manage.py seed_devices
python manage.py seed_devices
```

The command uses `get_or_create(device_id=..., defaults=...)` and never updates or deletes existing records. On a fresh database the first run creates 15 devices (5 of each type, 11 online, 4 offline, 5 locations); the second run creates 0. Existing learner records remain intact, so dashboard totals can be higher than 15. Run the command only when you want these demonstration rows in your local database.

## MTV Request Flow

Browser request -> URL pattern -> view -> Device model/ORM -> SQLite -> Django template -> browser response. Admin is a separate built-in URL route backed by the same model and database.

## Evidence Checklist

- Admin list showing Devices, search/filter controls, and Add/Change actions.
- Dashboard showing 15 total, 11 online, 4 offline, and 5 locations on a fresh database after seeding.
- Inventory search and status/type filter results, including the clear-filters state.
- Add Device link opening Django Admin's device creation form.
- First and second `seed_devices` outputs and passing `python manage.py test` results.