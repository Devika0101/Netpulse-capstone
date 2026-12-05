from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
DEMO_USERS = (
    ("demo_admin", "admin", "DEMO_ADMIN_PASSWORD"),
    ("demo_viewer", "viewer", "DEMO_VIEWER_PASSWORD"),
)
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 256


def load_passwords(path: Path = ENV_FILE) -> dict[str, str]:
    values = dotenv_values(path, interpolate=False)
    passwords = {}
    for _username, _role, variable in DEMO_USERS:
        value = values.get(variable)
        if (
            not value
            or value.startswith("replace-with-")
            or not MIN_PASSWORD_LENGTH <= len(value) <= MAX_PASSWORD_LENGTH
        ):
            raise ValueError(
                f"Set {variable} in the local .env to a private password "
                f"of {MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_LENGTH} characters."
            )
        passwords[variable] = value
    return passwords


def seed_users(session: Session, passwords: dict[str, str]) -> tuple[int, int]:
    created = 0
    existing = 0
    for username, role, variable in DEMO_USERS:
        user = session.scalar(select(UserRow).where(UserRow.username == username))
        if user is not None:
            existing += 1
            continue
        session.add(UserRow(
            username=username,
            hashed_password=hash_password(passwords[variable]),
            role=role,
            is_active=True,
        ))
        session.flush()
        created += 1
    return created, existing


def main() -> None:
    try:
        passwords = load_passwords()
    except ValueError as error:
        raise SystemExit(str(error)) from None

    if not inspect(engine).has_table("users"):
        raise SystemExit("The users table is missing; start the API to initialize it first.")

    with SessionLocal.begin() as session:
        created, existing = seed_users(session, passwords)
    print(f"Created: {created}; existing: {existing}")


if __name__ == "__main__":
    main()