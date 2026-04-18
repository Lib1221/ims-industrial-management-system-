from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends, Query

from app.db import get_db
from app.deps_auth import verify_device_api_key_optional
from app.models import Device, TelemetryReading, Zone
from app.schemas import TelemetryIn, TelemetryReadingOut
from app.services.ingest import ingest_telemetry

router = APIRouter(prefix="/telemetry")


@router.post("", response_model=dict)
def post_telemetry(
    body: TelemetryIn,
    db: Session = Depends(get_db),
    _: None = Depends(verify_device_api_key_optional),
):
    """HTTP ingress for devices or simulators (same payload as MQTT JSON)."""
    ingest_telemetry(
        db,
        device_external_id=body.device_id,
        zone_slug=body.zone_id,
        temperature_c=body.temperature_c,
        smoke_ppm=body.smoke_ppm,
        flame=body.flame,
        payload=body.model_dump(),
    )
    db.commit()
    return {"ok": True}


@router.get("/recent", response_model=list[TelemetryReadingOut])
def recent_readings(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=500),
):
    q = (
        select(TelemetryReading, Device, Zone)
        .join(Device, TelemetryReading.device_id == Device.id)
        .join(Zone, Device.zone_id == Zone.id)
        .order_by(TelemetryReading.recorded_at.desc())
        .limit(limit)
    )
    rows = db.execute(q).all()
    out: list[TelemetryReadingOut] = []
    for r, dev, zone in rows:
        out.append(
            TelemetryReadingOut(
                id=r.id,
                device_id=dev.id,
                external_id=dev.external_id,
                zone_slug=zone.slug,
                recorded_at=r.recorded_at,
                temperature_c=r.temperature_c,
                smoke_ppm=r.smoke_ppm,
                flame=r.flame,
            )
        )
    return out


@router.get("/series", response_model=list[TelemetryReadingOut])
def telemetry_series_for_chart(
    db: Session = Depends(get_db),
    device_external_id: str | None = Query(None, alias="device"),
    limit: int = Query(120, ge=10, le=500),
):
    """Latest `limit` points in chronological order (for charts)."""
    q = (
        select(TelemetryReading, Device, Zone)
        .join(Device, TelemetryReading.device_id == Device.id)
        .join(Zone, Device.zone_id == Zone.id)
    )
    if device_external_id:
        q = q.where(Device.external_id == device_external_id)
    q = q.order_by(TelemetryReading.recorded_at.desc()).limit(limit)
    rows = list(reversed(db.execute(q).all()))

    out: list[TelemetryReadingOut] = []
    for r, dev, zone in rows:
        out.append(
            TelemetryReadingOut(
                id=r.id,
                device_id=dev.id,
                external_id=dev.external_id,
                zone_slug=zone.slug,
                recorded_at=r.recorded_at,
                temperature_c=r.temperature_c,
                smoke_ppm=r.smoke_ppm,
                flame=r.flame,
            )
        )
    return out
