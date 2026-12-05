# NetPulse Capstone Portfolio

NetPulse is a device-monitoring capstone developed across multiple hands-on labs. The FastAPI/React application and the Django application are independent projects with separate SQLite databases.

## Capstone Projects

| Lab | Project | Code | Guide | Evidence |
| --- | --- | --- | --- | --- |
| Hands-on 1-7 | FastAPI, SQLAlchemy, SQLite, React, analytics and device workflows | [FastAPI project](capstones/netpulse-fastapi/) | [FastAPI guide](readmes/NetPulse-FastAPI-README.md) | [Hands-on 7 evidence](evidence/NetPulse-HandsOn-7-Evidence.pdf) |
| Hands-on 8 | Independent Django ORM, Admin and server-rendered dashboard | [Django project](capstones/netpulse-django/) | [Django guide](readmes/NetPulse-Django-README.md) | [Hands-on 8 evidence](evidence/NetPulse-HandsOn8-Django-Evidence.pdf) |
| Hands-on 9 | Incremental FastAPI/React authentication and role-based access | [Secured FastAPI project](capstones/netpulse-fastapi/) | [Security assessment](capstones/netpulse-fastapi/SECURITY_ASSESSMENT.md) | [Hands-on 9 evidence](evidence/NetPulse-HandsOn9-Evidence.pdf) |

Hands-on 9 continues the existing FastAPI project rather than duplicating its source. Its previous Hands-on 7 source archive remains in `capstones/netpulse-fastapi/archive/`. Earlier evidence and screenshots are listed in the [evidence index](readmes/Evidence-Index.md).

## Repository Layout

```text
capstones/
  netpulse-fastapi/  FastAPI/React source, tests, and Hands-on 9 security
  netpulse-django/   Independent Django project
evidence/            Capstone PDFs and screenshots
readmes/             Detailed project guides and evidence index
```

## Getting Started

For Hands-on 9, follow the [FastAPI guide](readmes/NetPulse-FastAPI-README.md) for setup, local-only demo passwords, seeding, and server commands. The React dashboard requires a seeded Admin or Viewer account. Local SQLite databases, virtual environments, and `.env` files are ignored; never commit credentials.

For Hands-on 8, follow the [Django guide](readmes/NetPulse-Django-README.md). It uses its own database and does not import the FastAPI application or data.

Hands-on 9 is a local learning project, not a production security configuration. Use HTTPS and managed secrets for deployment; MFA, token refresh/revocation, password reset, and production rate limiting are not implemented.