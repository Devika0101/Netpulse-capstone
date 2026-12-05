import pytest

from app.models import DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def repository() -> InMemoryDeviceRepository:
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository: InMemoryDeviceRepository) -> DeviceService:
    return DeviceService(repository)


def test_register_stores_device(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = DeviceResponse(
        device_id=42,
        name="Router",
        device_type="router",
        ip_address="10.0.0.1",
    )

    assert service.register(device) == device
    assert repository.get_device(device.device_id) == device


def test_register_rejects_duplicate_device_ids(service: DeviceService) -> None:
    device = DeviceResponse(
        device_id=42,
        name="Router",
        device_type="router",
        ip_address="10.0.0.1",
    )
    service.register(device)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device)


def test_empty_device_summary(service: DeviceService) -> None:
    summary = service.get_device_summary()

    assert summary.total_devices == 0
    assert summary.online_count == 0
    assert summary.offline_count == 0
    assert summary.device_types == []


def test_device_summary_counts_devices_and_sorts_unique_types(
    service: DeviceService,
) -> None:
    service.register(
        DeviceResponse(
            device_id=1,
            name="Router",
            device_type="router",
            ip_address="10.0.0.1",
            status="online",
        )
    )
    service.register(
        DeviceResponse(
            device_id=2,
            name="Switch",
            device_type="switch",
            ip_address="10.0.0.2",
            status="offline",
        )
    )
    service.register(
        DeviceResponse(
            device_id=3,
            name="Backup router",
            device_type="router",
            ip_address="10.0.0.3",
            status="online",
        )
    )

    summary = service.get_device_summary()

    assert summary.total_devices == 3
    assert summary.online_count == 2
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_get_and_update_missing_device_raise_domain_error(
    service: DeviceService,
) -> None:
    with pytest.raises(DeviceNotFoundError):
        service.get(999)
    with pytest.raises(DeviceNotFoundError):
        service.update_status(999, StatusUpdate(status="offline"))


def test_initial_offline_registration_does_not_create_alert(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = DeviceResponse(
        device_id=7,
        name="Offline server",
        device_type="server",
        ip_address="10.0.0.7",
        status="offline",
    )

    service.register(device)

    assert repository.list_alerts() == []


def test_online_to_offline_creates_one_alert_even_after_repeated_update(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = DeviceResponse(
        device_id=8,
        name="Online switch",
        device_type="switch",
        ip_address="10.0.0.8",
        status="online",
    )
    service.register(device)

    service.update_status(device.device_id, StatusUpdate(status="offline"))
    assert len(repository.list_alerts()) == 1

    service.update_status(device.device_id, StatusUpdate(status="offline"))
    alerts = repository.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == device.device_id
    assert alerts[0].message == "Device 8 went offline."
    assert alerts[0].timestamp.utcoffset().total_seconds() == 0