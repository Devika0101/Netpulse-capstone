# Netpulse API

Install dependencies with `pip install -r requirements.txt`, then start the development server:

```bash
uvicorn app.main:app --reload
```

The API documentation is available at `/docs`. Device data is held in memory and resets when the process restarts.