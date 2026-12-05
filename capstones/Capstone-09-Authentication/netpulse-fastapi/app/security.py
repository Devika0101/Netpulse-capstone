import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

from app.config import JWT_ACCESS_TOKEN_EXPIRE, JWT_ALGORITHM, JWT_SECRET_KEY


_password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = _password_hash.hash(secrets.token_urlsafe(32))


def hash_password(password: str) -> str:
	return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str | None) -> bool:
	encoded_hash = hashed_password or DUMMY_PASSWORD_HASH
	try:
		return _password_hash.verify(password, encoded_hash)
	except (HashVerificationError, UnknownHashError, TypeError, ValueError):
		return False


def create_access_token(
	subject: str,
	*,
	expires_delta: timedelta | None = None,
) -> str:
	issued_at = datetime.now(timezone.utc)
	expires_at = issued_at + (
		expires_delta if expires_delta is not None else JWT_ACCESS_TOKEN_EXPIRE
	)
	return jwt.encode(
		{
			"sub": subject,
			"iat": issued_at,
			"exp": expires_at,
		},
		JWT_SECRET_KEY,
		algorithm=JWT_ALGORITHM,
	)


def decode_access_token(token: str) -> str | None:
	try:
		claims = jwt.decode(
			token,
			JWT_SECRET_KEY,
			algorithms=[JWT_ALGORITHM],
			options={"require": ["sub", "iat", "exp"]},
		)
	except (jwt.PyJWTError, TypeError, ValueError):
		return None

	subject = claims.get("sub")
	return subject if isinstance(subject, str) and subject else None