from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from scripts.seed_demo_alerts import cleanup_demo_alerts, seed_demo_alerts


def test_demo_alert_seed_is_idempotent_and_cleanup_preserves_user_data(
    tmp_path: Path,
) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'demo-alerts.db'}")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    try:
        with session_factory.begin() as session:
            router = DeviceRow(
                name="Cisco-Core-Router-01",
                device_type="router",
                ip_address="192.0.2.61",
                status="online",
            )
            switch = DeviceRow(
                name="Cisco-Edge-Switch-01",
                device_type="switch",
                ip_address="192.0.2.62",
                status="online",
            )
            server = DeviceRow(
                name="App-Server-01",
                device_type="server",
                ip_address="192.0.2.63",
                status="online",
            )
            session.add_all([router, switch, server])
            session.flush()
            session.add(
                AlertRow(
                    device_id=switch.device_id,
                    message="Existing user alert",
                    timestamp=datetime(2026, 12, 1, tzinfo=timezone.utc),
                )
            )
            session.flush()
            device_ids_before = [router.device_id, switch.device_id, server.device_id]

        with session_factory.begin() as session:
            inserted_ids, skipped = seed_demo_alerts(session)
        assert len(inserted_ids) == 4
        assert skipped == 0

        with session_factory.begin() as session:
            inserted_again, skipped_again = seed_demo_alerts(session)
        assert inserted_again == []
        assert skipped_again == 4

        with session_factory() as session:
            alerts_before_cleanup = session.scalars(
                select(AlertRow).order_by(AlertRow.alert_id)
            ).all()
            assert len(alerts_before_cleanup) == 5
            assert sum("[DEMO-HO7-" in alert.message for alert in alerts_before_cleanup) == 4
            assert sum(alert.device_id == device_ids_before[0] for alert in alerts_before_cleanup) == 2
            assert any(alert.message == "Existing user alert" for alert in alerts_before_cleanup)
            devices_before_cleanup = session.scalars(
                select(DeviceRow).order_by(DeviceRow.device_id)
            ).all()
            device_state = [
                (device.device_id, device.name, device.ip_address, device.status)
                for device in devices_before_cleanup
            ]

        with session_factory.begin() as session:
            deleted_ids = cleanup_demo_alerts(session)
        assert deleted_ids == inserted_ids
        with session_factory.begin() as session:
            assert cleanup_demo_alerts(session) == []

        with session_factory() as session:
            remaining_alerts = session.scalars(select(AlertRow)).all()
            assert len(remaining_alerts) == 1
            assert remaining_alerts[0].message == "Existing user alert"
            remaining_devices = session.scalars(
                select(DeviceRow).order_by(DeviceRow.device_id)
            ).all()
            assert [
                (device.device_id, device.name, device.ip_address, device.status)
                for device in remaining_devices
            ] == device_state
    finally:
        engine.dispose()