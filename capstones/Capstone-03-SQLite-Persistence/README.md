# Netpulse API

Install dependencies with `pip install -r requirements.txt`, then start the development server:

```bash
uvicorn app.main:app --reload
```

The API documentation is available at `/docs`. Device and alert records are persisted in the local SQLite database `netpulse.db`.

## Runtime

Uvicorn is the ASGI server, and FastAPI is the ASGI application. ASGI supports async endpoints such as the simulated probe. The probe performs a synchronous SQLAlchemy lookup before awaiting its simulation, which can block the event loop; this is a small-lab trade-off. In production, use a synchronous `def` route for synchronous database work or an async database driver. Older WSGI interfaces are synchronous and do not provide the same native async request handling.