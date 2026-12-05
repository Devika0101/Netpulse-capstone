from datetime import timedelta

from app.security import (
	create_access_token,
	decode_access_token,
	hash_password,
	verify_password,
)


def test_argon2_password_hash_round_trip_and_mismatch() -> None:
	password = "test-password-only"
	hashed_password = hash_password(password)

	assert hashed_password != password
	assert hashed_password.startswith("$argon2id$")
	assert verify_password(password, hashed_password) is True
	assert verify_password("incorrect-password", hashed_password) is False


def test_malformed_password_hash_is_rejected_safely() -> None:
	assert verify_password("any-password", "not-a-valid-hash") is False
	assert verify_password("any-password", None) is False


def test_jwt_contains_required_claims_and_round_trips() -> None:
	token = create_access_token("test-user")

	assert decode_access_token(token) == "test-user"


def test_expired_jwt_is_rejected() -> None:
	token = create_access_token("test-user", expires_delta=timedelta(seconds=-1))

	assert decode_access_token(token) is None