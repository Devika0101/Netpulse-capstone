from app.models import DeviceCreate
from app.routes.devices import create_device, get_device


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