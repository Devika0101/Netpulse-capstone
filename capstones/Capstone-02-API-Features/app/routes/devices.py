from fastapi import APIRouter, status

from app.dependencies import device_service
from app.models import (
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    ProbeResponse,
    StatusUpdate,
)
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=list[DeviceResponse])
def list_devices() -> list[DeviceResponse]:
    return device_service.list()


@router.get("/summary", response_model=DeviceSummary)
def get_device_summary() -> DeviceSummary:
    return device_service.get_device_summary()


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
)
def create_device(data: DeviceCreate) -> DeviceResponse:
    return device_service.create_device(data)


@router.get(
    "/{device_id}/probe",
    response_model=ProbeResponse,
    responses={404: {"description": "Device not found."}},
)
async def probe_device(device_id: int) -> ProbeResponse:
    device_service.get_device(device_id)
    result = await simulate_device_probe(str(device_id))
    return ProbeResponse(**result)


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
)
def get_device(device_id: int) -> DeviceResponse:
    return device_service.get(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
)
def update_device_status(device_id: int, data: StatusUpdate) -> DeviceResponse:
    return device_service.update_status(device_id, data)