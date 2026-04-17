from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends

from app.db import get_db
from app.models import Device, Zone
from app.schemas import DeviceListItemOut

router = APIRouter(prefix="/devices")


@router.get("", response_model=list[DeviceListItemOut])
def list_devices(db: Session = Depends(get_db)):
    """All registered devices with zone slug and last telemetry/contact time."""
    rows = db.execute(
        select(Device, Zone.slug)
        .join(Zone, Device.zone_id == Zone.id)
        .order_by(Zone.slug, Device.external_id)
    ).all()
    return [
        DeviceListItemOut(
            id=d.id,
            zone_slug=slug,
            external_id=d.external_id,
            label=d.label,
            last_seen_at=d.last_seen_at,
        )
        for d, slug in rows
    ]
