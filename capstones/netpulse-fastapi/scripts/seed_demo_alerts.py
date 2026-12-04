import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, inspect, select
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db.database import SessionLocal, engine
from app.db.models import AlertRow, DeviceRow


DEMO_ALERTS = (
    ("DEMO-HO7-01", "Cisco-Core-Router-01", "Demo packet-loss alert."),
    ("DEMO-HO7-02", "Cisco-Core-Router-01", "Demo interface-errors alert."),
    ("DEMO-HO7-03", "Cisco-Edge-Switch-01", "Demo link-flap alert."),
    ("DEMO-HO7-04", "App-Server-01", "Demo probe-latency alert."),
)
DEMO_MESSAGE_PREFIX = "[DEMO-HO7-"


def seed_demo_alerts(session: Session) -> tuple[list[int], int]:
    device_names = {device_name for _, device_name, _ in DEMO_ALERTS}
    devices = session.scalars(
        select(DeviceRow).where(DeviceRow.name.in_(device_names))
    ).all()
    devices_by_name = {device.name: device for device in devices}
    missing_names = device_names - devices_by_name.keys()
    if missing_names:
        raise ValueError(
            "Required demo alert devices are missing: "
            + ", ".join(sorted(missing_names))
        )

    existing_messages = session.scalars(
        select(AlertRow.message).where(
            AlertRow.message.like(f"{DEMO_MESSAGE_PREFIX}%")
        )
    ).all()
    existing_keys = {
        message.split("]", maxsplit=1)[0].removeprefix("[")
        for message in existing_messages
    }

    inserted_ids = []
    skipped = 0
    created_at = datetime.now(timezone.utc)
    for index, (key, device_name, detail) in enumerate(DEMO_ALERTS):
        if key in existing_keys:
            skipped += 1
            continue

        alert = AlertRow(
            device_id=devices_by_name[device_name].device_id,
            message=f"[{key}] {detail}",
            timestamp=created_at - timedelta(seconds=index),
        )
        session.add(alert)
        session.flush()
        inserted_ids.append(alert.alert_id)

    return inserted_ids, skipped


def cleanup_demo_alerts(session: Session) -> list[int]:
    demo_alert_ids = session.scalars(
        select(AlertRow.alert_id)
        .where(AlertRow.message.like(f"{DEMO_MESSAGE_PREFIX}%"))
        .order_by(AlertRow.alert_id)
    ).all()
    if demo_alert_ids:
        session.execute(
            delete(AlertRow).where(AlertRow.alert_id.in_(demo_alert_ids))
        )
    return demo_alert_ids


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed or remove only the marked Hands-on 7 demo alerts."
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="delete only alerts whose messages start with [DEMO-HO7-",
    )
    args = parser.parse_args()

    inspector = inspect(engine)
    if not inspector.has_table("devices") or not inspector.has_table("alerts"):
        raise SystemExit("The existing devices and alerts tables are required.")

    with SessionLocal.begin() as session:
        if args.cleanup:
            deleted_ids = cleanup_demo_alerts(session)
            print(f"Deleted {len(deleted_ids)} demo alert(s): {deleted_ids}")
        else:
            inserted_ids, skipped = seed_demo_alerts(session)
            print(
                f"Inserted {len(inserted_ids)} demo alert(s): {inserted_ids}; "
                f"skipped {skipped} existing demo alert(s)."
            )


if __name__ == "__main__":
    main()