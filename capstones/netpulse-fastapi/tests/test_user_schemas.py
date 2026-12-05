from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas import LoginRequest, TokenResponse, UserResponse


def test_login_request_requires_nonempty_credentials_and_forbids_extras() -> None:
    request = LoginRequest(username=" viewer ", password="sample-only")
    assert request.username == "viewer"

    with pytest.raises(ValidationError):
        LoginRequest(username="", password="sample-only")
    with pytest.raises(ValidationError):
        LoginRequest(username="viewer", password="sample-only", is_admin=True)


def test_user_response_excludes_password_hash() -> None:
    response = UserResponse(
        user_id=1,
        username="viewer",
        role="viewer",
        is_active=True,
        created_at=datetime(2026, 12, 4, tzinfo=timezone.utc),
    )

    assert set(response.model_dump()) == {
        "user_id", "username", "role", "is_active", "created_at"
    }
    assert "hashed_password" not in UserResponse.model_fields


def test_user_response_rejects_unrecognized_roles() -> None:
    with pytest.raises(ValidationError):
        UserResponse(
            user_id=1,
            username="viewer",
            role="operator",
            is_active=True,
            created_at=datetime(2026, 12, 4, tzinfo=timezone.utc),
        )


def test_token_response_has_safe_bearer_shape() -> None:
    token = TokenResponse(access_token="placeholder-token", expires_in=1800)
    assert token.token_type == "bearer"
    assert token.expires_in == 1800