import csv
from io import StringIO

from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends, Query, Response

from app.db import get_db
from app.deps_auth import require_roles
from app.models import Alarm, Device, TelemetryReading, Zone

router = APIRouter(
    prefix="/export",
    dependencies=[Depends(require_roles("admin", "operator", "viewer"))],
)


@router.get("/alarms.csv")
def export_alarms_csv(
    db: Session = Depends(get_db),
    limit: int = Query(5000, ge=1, le=50_000),
):
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "id",
            "created_at",
            "level",
            "status",
            "zone_slug",
            "device_external_id",
            "message",
            "acknowledged_at",
        ]
    )
    q = (
        select(Alarm, Device, Zone)
        .join(Device, Alarm.device_id == Device.id)
        .join(Zone, Alarm.zone_id == Zone.id)
        .order_by(Alarm.created_at.desc())
        .limit(limit)
    )
    for a, dev, zone in db.execute(q).all():
        w.writerow(
            [
                a.id,
                a.created_at.isoformat(),
                a.level,
                a.status,
                zone.slug,
                dev.external_id,
                a.message.replace("\n", " ").replace("\r", " "),
                a.acknowledged_at.isoformat() if a.acknowledged_at else "",
            ]
        )

    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ims-alarms.csv"'},
    )


@router.get("/telemetry.csv")
def export_telemetry_csv(
    db: Session = Depends(get_db),
    limit: int = Query(5000, ge=1, le=50_000),
):
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "id",
            "recorded_at",
            "zone_slug",
            "device_external_id",
            "temperature_c",
            "smoke_ppm",
            "flame",
        ]
    )
    q = (
        select(TelemetryReading, Device, Zone)
        .join(Device, TelemetryReading.device_id == Device.id)
        .join(Zone, Device.zone_id == Zone.id)
        .order_by(TelemetryReading.recorded_at.desc())
        .limit(limit)
    )
    for r, dev, zone in db.execute(q).all():
        w.writerow(
            [
                r.id,
                r.recorded_at.isoformat(),
                zone.slug,
                dev.external_id,
                r.temperature_c if r.temperature_c is not None else "",
                r.smoke_ppm if r.smoke_ppm is not None else "",
                "" if r.flame is None else ("1" if r.flame else "0"),
            ]
        )

    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ims-telemetry.csv"'},
    )
