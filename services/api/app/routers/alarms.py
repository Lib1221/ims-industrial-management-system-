from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends, HTTPException, Query

from app.db import get_db
from app.deps_auth import require_roles
from app.models import Alarm, Device, User, Zone
from app.schemas import AlarmAckBody, AlarmOut
from app.services import audit as audit_svc

router = APIRouter(prefix="/alarms")


@router.get("", response_model=list[AlarmOut])
def list_alarms(
    db: Session = Depends(get_db),
    status: str | None = Query(None, description="Filter: active | acknowledged | cleared"),
    limit: int = Query(100, ge=1, le=500),
):
    q = (
        select(Alarm, Device, Zone)
        .join(Device, Alarm.device_id == Device.id)
        .join(Zone, Alarm.zone_id == Zone.id)
        .order_by(Alarm.created_at.desc())
        .limit(limit)
    )
    if status:
        q = q.where(Alarm.status == status)
    rows = db.execute(q).all()
    out: list[AlarmOut] = []
    for a, dev, zone in rows:
        out.append(
            AlarmOut(
                id=a.id,
                zone_id=a.zone_id,
                device_id=a.device_id,
                external_id=dev.external_id,
                zone_slug=zone.slug,
                level=a.level,
                status=a.status,
                message=a.message,
                created_at=a.created_at,
                acknowledged_at=a.acknowledged_at,
            )
        )
    return out


@router.patch("/{alarm_id}/acknowledge", response_model=AlarmOut)
def acknowledge_alarm(
    alarm_id: int,
    body: AlarmAckBody | None = None,
    db: Session = Depends(get_db),
    actor_user: User = Depends(require_roles("admin", "operator")),
):
    a = db.get(Alarm, alarm_id)
    if not a:
        raise HTTPException(status_code=404, detail="Alarm not found")
    if a.status != "active":
        raise HTTPException(status_code=400, detail="Alarm is not active")

    dev = db.get(Device, a.device_id)
    if not dev:
        raise HTTPException(status_code=500, detail="Device missing for alarm")

    actor = (body.operator.strip() if body and body.operator else None) or actor_user.username

    audit_svc.log_event(
        db,
        event_type="alarm_acknowledged",
        summary=f"Alarm #{alarm_id} acknowledged ({a.level}) · {dev.external_id}",
        detail={"alarm_id": alarm_id, "level": a.level},
        actor=actor,
    )

    a.status = "acknowledged"
    a.acknowledged_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(a)
    zone = db.get(Zone, a.zone_id)
    assert dev and zone
    return AlarmOut(
        id=a.id,
        zone_id=a.zone_id,
        device_id=a.device_id,
        external_id=dev.external_id,
        zone_slug=zone.slug,
        level=a.level,
        status=a.status,
        message=a.message,
        created_at=a.created_at,
        acknowledged_at=a.acknowledged_at,
    )
