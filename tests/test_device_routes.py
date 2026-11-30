import asyncio
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from app.dependencies import get_device_service
from app.models import DeviceCreate
from app.routes.devices import create_device, get_device, probe_device
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceNotFoundError
from app.services.probe import simulate_device_probe


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    yield factory
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_device_data_is_available_across_requests(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        created = create_device(
            DeviceCreate(
                name="Request-persistent router",
                device_type="router",
                ip_address="192.0.2.10",
            ),
            get_device_service(session),
        )
        session.commit()

    with session_factory() as session:
        retrieved = get_device(created.device_id, get_device_service(session))

    assert retrieved.name == "Request-persistent router"


def test_simulated_probe_returns_deterministic_result() -> None:
    result = asyncio.run(simulate_device_probe("42"))

    assert result == {"device_id": "42", "reachable": True, "simulated": True}


def test_probe_requires_an_existing_device(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        with pytest.raises(DeviceNotFoundError):
            asyncio.run(probe_device(999999, get_device_service(session)))


def test_probe_does_not_change_device_status_or_alerts(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        device_service = get_device_service(session)
        repository = SQLAlchemyDeviceRepository(session)
        device = device_service.create_device(
            DeviceCreate(
                name="Probe target",
                device_type="server",
                ip_address="192.0.2.11",
                status="online",
            )
        )
        alerts_before = repository.list_alerts()

        result = asyncio.run(probe_device(device.device_id, device_service))

        assert result.device_id == str(device.device_id)
        assert device_service.get_device(device.device_id).status == "online"
        assert repository.list_alerts() == alerts_before


def test_database_dependency_commits_success_and_rolls_back_exceptions(
    session_factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.db import database

    monkeypatch.setattr(database, "SessionLocal", session_factory)
    session_generator = database.get_session()
    session = next(session_generator)
    session.add(
        DeviceRow(
            name="Committed device",
            device_type="server",
            ip_address="192.0.2.12",
            status="online",
        )
    )
    with pytest.raises(StopIteration):
        next(session_generator)

    with session_factory() as verify_session:
        assert verify_session.query(DeviceRow).count() == 1

    failed_generator = database.get_session()
    failed_session = next(failed_generator)
    failed_session.add(
        DeviceRow(
            name="Rolled back device",
            device_type="server",
            ip_address="192.0.2.13",
            status="online",
        )
    )
    with pytest.raises(RuntimeError, match="request failed"):
        failed_generator.throw(RuntimeError("request failed"))

    with session_factory() as verify_session:
        assert verify_session.query(DeviceRow).count() == 1


def test_offline_transition_rolls_back_device_and_alert_together(
    session_factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.db import database
    from app.models import StatusUpdate
    from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository

    with session_factory() as seed_session:
        device = DeviceRow(
            name="Rollback target",
            device_type="server",
            ip_address="192.0.2.14",
            status="online",
        )
        seed_session.add(device)
        seed_session.commit()
        device_id = device.device_id

    monkeypatch.setattr(database, "SessionLocal", session_factory)
    session_generator = database.get_session()
    session = next(session_generator)
    device_service = get_device_service(session)
    device_service.update_status(device_id, StatusUpdate(status="offline"))

    assert device_service.get_device(device_id).status == "offline"
    assert len(SQLAlchemyDeviceRepository(session).list_alerts()) == 1

    with pytest.raises(RuntimeError, match="request failed after staging alert"):
        session_generator.throw(RuntimeError("request failed after staging alert"))

    with session_factory() as verify_session:
        persisted_device = verify_session.get(DeviceRow, device_id)
        assert persisted_device is not None
        assert persisted_device.status == "online"
        assert SQLAlchemyDeviceRepository(verify_session).list_alerts() == []


def test_sqlalchemy_alert_storage_maps_alert_fields(
    session_factory: sessionmaker[Session],
) -> None:
    from datetime import datetime, timezone

    from app.models import AlertResponse

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        alert = AlertResponse(
            device_id=1,
            message="Device 1 went offline.",
            timestamp=datetime.now(timezone.utc),
        )
        repository.save_alert(alert)
        session.commit()

    with session_factory() as session:
        stored = SQLAlchemyDeviceRepository(session).list_alerts()
        assert stored == [alert]