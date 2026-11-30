import asyncio

import pytest

from app.dependencies import device_service, repository
from app.models import DeviceCreate
from app.routes.devices import create_device, get_device, probe_device
from app.services.device_service import DeviceNotFoundError
from app.services.probe import simulate_device_probe


def test_device_data_is_available_across_requests() -> None:
    created = create_device(
        DeviceCreate(
            name="Request-persistent router",
            device_type="router",
            ip_address="192.0.2.10",
        )
    )
    retrieved = get_device(created.device_id)

    assert retrieved.name == "Request-persistent router"


def test_simulated_probe_returns_deterministic_result() -> None:
    result = asyncio.run(simulate_device_probe("42"))

    assert result == {"device_id": "42", "reachable": True, "simulated": True}


def test_probe_requires_an_existing_device() -> None:
    with pytest.raises(DeviceNotFoundError):
        asyncio.run(probe_device(999999))


def test_probe_does_not_change_device_status_or_alerts() -> None:
    device = device_service.create_device(
        DeviceCreate(
            name="Probe target",
            device_type="server",
            ip_address="192.0.2.11",
            status="online",
        )
    )
    alerts_before = repository.list_alerts()

    result = asyncio.run(probe_device(device.device_id))

    assert result.device_id == str(device.device_id)
    assert device_service.get_device(device.device_id).status == "online"
    assert repository.list_alerts() == alerts_before