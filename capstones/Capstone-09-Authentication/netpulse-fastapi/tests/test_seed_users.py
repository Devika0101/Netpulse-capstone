import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import UserRow
from app.security import verify_password
from scripts.seed_users import load_passwords, seed_users


@pytest.fixture
def session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'seed-test.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as database_session:
        yield database_session
    engine.dispose()


def test_seed_is_idempotent_and_preserves_existing_users(session):
    original = UserRow(
        username="demo_admin", hashed_password="learner-owned-hash",
        role="viewer", is_active=False,
    )
    session.add(original)
    session.flush()
    passwords = {
        "DEMO_ADMIN_PASSWORD": "temporary-admin-password",
        "DEMO_VIEWER_PASSWORD": "temporary-viewer-password",
    }

    assert seed_users(session, passwords) == (1, 1)
    assert seed_users(session, passwords) == (0, 2)
    session.refresh(original)
    assert (original.hashed_password, original.role, original.is_active) == (
        "learner-owned-hash", "viewer", False,
    )
    viewer = session.scalar(select(UserRow).where(UserRow.username == "demo_viewer"))
    assert viewer.role == "viewer" and viewer.is_active
    assert verify_password(passwords["DEMO_VIEWER_PASSWORD"], viewer.hashed_password)
    assert len(session.scalars(select(UserRow)).all()) == 2


def test_fresh_seed_creates_both_active_roles(session):
    passwords = {
        "DEMO_ADMIN_PASSWORD": "temporary-admin-password",
        "DEMO_VIEWER_PASSWORD": "temporary-viewer-password",
    }
    assert seed_users(session, passwords) == (2, 0)
    users = {user.username: user for user in session.scalars(select(UserRow))}
    assert users["demo_admin"].role == "admin" and users["demo_admin"].is_active
    assert users["demo_viewer"].role == "viewer" and users["demo_viewer"].is_active
    assert verify_password(passwords["DEMO_ADMIN_PASSWORD"], users["demo_admin"].hashed_password)


@pytest.mark.parametrize("value", ["", "short", "replace-with-a-private-password"])
def test_missing_short_or_placeholder_password_is_rejected(tmp_path, value):
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"DEMO_ADMIN_PASSWORD={value}\nDEMO_VIEWER_PASSWORD=valid-test-password\n"
    )
    with pytest.raises(ValueError, match="DEMO_ADMIN_PASSWORD") as error:
        load_passwords(env_file)
    assert "valid-test-password" not in str(error.value)