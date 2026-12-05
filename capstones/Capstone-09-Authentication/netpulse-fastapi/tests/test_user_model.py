from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import UserRow


@pytest.fixture
def isolated_session(tmp_path: Path):
    engine = create_engine(f"sqlite:///{tmp_path / 'users-test.db'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as session:
            yield session
    finally:
        engine.dispose()


def make_user(username: str, role: str = "viewer") -> UserRow:
    return UserRow(
        username=username,
        hashed_password="$argon2id$test-hash-not-a-real-credential",
        role=role,
    )


def test_user_username_is_unique_in_isolated_database(isolated_session: Session) -> None:
    isolated_session.add(make_user("viewer-one"))
    isolated_session.flush()

    isolated_session.add(make_user("viewer-one", role="admin"))
    with pytest.raises(IntegrityError):
        isolated_session.flush()


def test_user_role_is_constrained_in_isolated_database(isolated_session: Session) -> None:
    isolated_session.add(make_user("unknown-role", role="operator"))

    with pytest.raises(IntegrityError):
        isolated_session.flush()


def test_user_defaults_and_utc_creation_time(isolated_session: Session) -> None:
    user = make_user("active-viewer")
    isolated_session.add(user)
    isolated_session.flush()

    assert user.is_active is True
    assert user.created_at is not None
    assert user.created_at.utcoffset().total_seconds() == 0