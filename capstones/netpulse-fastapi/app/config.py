import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv, set_key


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(ENV_FILE)


def _get_or_create_jwt_secret() -> str:
	secret = os.getenv("JWT_SECRET_KEY", "").strip()
	if secret and not secret.startswith("replace-with-"):
		if len(secret) < 32:
			raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
		return secret

	secret = secrets.token_urlsafe(48)
	set_key(str(ENV_FILE), "JWT_SECRET_KEY", secret, quote_mode="never")
	ENV_FILE.chmod(0o600)
	os.environ["JWT_SECRET_KEY"] = secret
	return secret


def _get_cors_origins() -> tuple[str, ...]:
	configured = os.getenv("CORS_ALLOWED_ORIGINS", "")
	if configured.strip():
		return tuple(
			origin.strip().rstrip("/")
			for origin in configured.split(",")
			if origin.strip()
		)
	return ("http://localhost:5173", "http://127.0.0.1:5173")


JWT_SECRET_KEY = _get_or_create_jwt_secret()
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
JWT_ACCESS_TOKEN_EXPIRE = timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
CORS_ALLOWED_ORIGINS = _get_cors_origins()