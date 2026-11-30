from app import events
from app.models import DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    """Raised when registering a device ID that is already stored."""


class DeviceNotFoundError(Exception):
    """Raised when an operation references an unknown device ID."""


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, device: DeviceResponse) -> DeviceResponse:
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(
                f"Device {device.device_id} is already registered"
            )
        return self._repository.add_device(device)

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def get(self, device_id: int) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} was not found")
        return device

    def create_device(self, data: DeviceCreate) -> DeviceResponse:
        return self._repository.add_device(data)

    def update_status(self, device_id: int, data: StatusUpdate) -> DeviceResponse:
        previous = self._repository.get_device(device_id)
        if previous is None:
            raise DeviceNotFoundError(f"Device {device_id} was not found")

        device = self._repository.update_status(device_id, data)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} was not found")
        if previous.status == "online" and device.status == "offline":
            events.create_offline_alert(self._repository, device_id)
        return device

    def delete_device(self, device_id: int) -> DeviceResponse:
        device = self._repository.delete_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} was not found")
        return device