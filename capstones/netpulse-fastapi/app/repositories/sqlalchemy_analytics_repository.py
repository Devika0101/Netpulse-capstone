from datetime import timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    DeviceAlertCount,
    DeviceAnalytics,
    DeviceTypeAnalytics,
    LatestAlertAnalytics,
)


DEVICE_TYPES = ("router", "switch", "server")
LATEST_ALERT_LIMIT = 10


class SQLAlchemyAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_device_analytics(self) -> DeviceAnalytics:
        grouped_device_counts = self._session.execute(
            select(
                DeviceRow.device_type,
                DeviceRow.status,
                func.count(DeviceRow.device_id),
            )
            .where(
                and_(
                    DeviceRow.device_type.in_(DEVICE_TYPES),
                    or_(
                        DeviceRow.status == "online",
                        DeviceRow.status == "offline",
                    ),
                )
            )
            .group_by(DeviceRow.device_type, DeviceRow.status)
        ).all()
        grouped_counts = {
            (device_type, device_status): count
            for device_type, device_status, count in grouped_device_counts
        }
        device_type_counts = [
            DeviceTypeAnalytics(
                device_type=device_type,
                online_count=grouped_counts.get((device_type, "online"), 0),
                offline_count=grouped_counts.get((device_type, "offline"), 0),
                total_count=(
                    grouped_counts.get((device_type, "online"), 0)
                    + grouped_counts.get((device_type, "offline"), 0)
                ),
            )
            for device_type in DEVICE_TYPES
        ]

        total_devices = self._session.scalar(
            select(func.count(DeviceRow.device_id))
        ) or 0
        online_count = sum(item.online_count for item in device_type_counts)
        offline_count = sum(item.offline_count for item in device_type_counts)
        total_alerts = self._session.scalar(
            select(func.count(AlertRow.alert_id))
        ) or 0

        alert_count = func.count(AlertRow.alert_id)
        alert_counts_by_device = self._session.execute(
            select(DeviceRow.device_id, DeviceRow.name, alert_count)
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(DeviceRow.device_id)
        ).all()
        repeated_alert_rows = self._session.execute(
            select(DeviceRow.device_id, DeviceRow.name, alert_count)
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(alert_count > 1)
            .order_by(alert_count.desc(), DeviceRow.device_id)
        ).all()

        latest_alert_ids = (
            select(AlertRow.alert_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.alert_id.desc())
            .limit(LATEST_ALERT_LIMIT)
            .subquery()
        )
        latest_alert_rows = self._session.execute(
            select(
                AlertRow.alert_id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(latest_alert_ids, AlertRow.alert_id == latest_alert_ids.c.alert_id)
            .outerjoin(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.alert_id.desc())
        ).all()

        return DeviceAnalytics(
            total_devices=total_devices,
            online_count=online_count,
            offline_count=offline_count,
            device_type_counts=device_type_counts,
            total_alerts=total_alerts,
            alert_counts_by_device=[
                DeviceAlertCount(
                    device_id=device_id,
                    device_name=name,
                    alert_count=count,
                )
                for device_id, name, count in alert_counts_by_device
            ],
            repeated_alert_devices=[
                DeviceAlertCount(
                    device_id=device_id,
                    device_name=name,
                    alert_count=count,
                )
                for device_id, name, count in repeated_alert_rows
            ],
            latest_alerts=[
                LatestAlertAnalytics(
                    alert_id=alert_id,
                    device_id=device_id,
                    device_name=device_name,
                    message=message,
                    timestamp=(
                        timestamp.replace(tzinfo=timezone.utc)
                        if timestamp.tzinfo is None
                        else timestamp
                    ),
                )
                for alert_id, device_id, device_name, message, timestamp
                in latest_alert_rows
            ],
        )