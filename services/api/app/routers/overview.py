from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends

from app.db import get_db
from app.models import Alarm, Device, TelemetryReading, Zone
from app.schemas import OverviewOut

router = APIRouter()


@router.get("/overview", response_model=OverviewOut)
def overview(db: Session = Depends(get_db)):
    zones = db.execute(select(func.count()).select_from(Zone)).scalar_one()
    devices = db.execute(select(func.count()).select_from(Device)).scalar_one()
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    readings_last_hour = db.execute(
        select(func.count()).where(TelemetryReading.recorded_at >= since)
    ).scalar_one()
    active_alarms = db.execute(
        select(func.count()).where(Alarm.status == "active")
    ).scalar_one()
    return OverviewOut(
        zones=int(zones),
        devices=int(devices),
        readings_last_hour=int(readings_last_hour),
        active_alarms=int(active_alarms),
    )
