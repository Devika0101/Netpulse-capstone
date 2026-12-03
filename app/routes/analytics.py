import structlog
from fastapi import APIRouter, Depends

from app.dependencies import get_analytics_service
from app.models import DeviceAnalytics
from app.services.analytics_service import AnalyticsService


router = APIRouter(prefix="/analytics", tags=["analytics"])
logger = structlog.get_logger(__name__)


@router.get("/devices", response_model=DeviceAnalytics)
def get_device_analytics(
    service: AnalyticsService = Depends(get_analytics_service, scope="function"),
) -> DeviceAnalytics:
    logger.info("device_analytics_requested")
    return service.get_device_analytics()