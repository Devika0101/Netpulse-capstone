import structlog

from app.models import DeviceAnalytics
from app.repositories.sqlalchemy_analytics_repository import (
    SQLAlchemyAnalyticsRepository,
)


logger = structlog.get_logger(__name__)


class AnalyticsService:
    def __init__(self, repository: SQLAlchemyAnalyticsRepository) -> None:
        self._repository = repository

    def get_device_analytics(self) -> DeviceAnalytics:
        analytics = self._repository.get_device_analytics()
        logger.info(
            "device_analytics_loaded",
            total_devices=analytics.total_devices,
            total_alerts=analytics.total_alerts,
            repeated_alert_devices=len(analytics.repeated_alert_devices),
        )
        return analytics