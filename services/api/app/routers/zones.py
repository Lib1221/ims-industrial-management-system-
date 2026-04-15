from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends

from app.db import get_db
from app.models import Device, Zone
from app.schemas import DeviceOut, ZoneOut

router = APIRouter(prefix="/zones")


@router.get("", response_model=list[ZoneOut])
def list_zones(db: Session = Depends(get_db)):
    zones = db.execute(select(Zone).order_by(Zone.slug)).scalars().all()
    out: list[ZoneOut] = []
    for z in zones:
        cnt = db.execute(select(func.count()).where(Device.zone_id == z.id)).scalar_one()
        out.append(
            ZoneOut(
                id=z.id,
                slug=z.slug,
                name=z.name,
                description=z.description,
                device_count=int(cnt),
            )
        )
    return out


@router.get("/{slug}/devices", response_model=list[DeviceOut])
def list_zone_devices(slug: str, db: Session = Depends(get_db)):
    zone = db.execute(select(Zone).where(Zone.slug == slug)).scalar_one_or_none()
    if not zone:
        return []
    devs = db.execute(select(Device).where(Device.zone_id == zone.id).order_by(Device.external_id)).scalars().all()
    return [DeviceOut.model_validate(d) for d in devs]
