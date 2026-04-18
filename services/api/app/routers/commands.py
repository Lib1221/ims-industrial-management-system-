from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends, HTTPException

from app.db import get_db
from app.deps_auth import require_roles
from app.models import Device, User
from app.schemas import DeviceCommandIn
from app.services import audit as audit_svc
from app.services import mqtt_command

router = APIRouter(prefix="/control")


@router.post("/devices/{external_id}/command")
def send_device_command(
    external_id: str,
    body: DeviceCommandIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    """
    Remote operator control — publishes JSON to MQTT **ims/device/{external_id}/cmd**.
    **ECE firmware must enforce safety limits** before actuating relays or pumps.
    """
    dev = db.execute(select(Device).where(Device.external_id == external_id)).scalar_one_or_none()
    if dev is None:
        raise HTTPException(status_code=404, detail="Device not registered")

    try:
        mqtt_command.publish_device_command(
            device_external_id=external_id,
            action=body.action,
            requested_by=user.username,
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"MQTT broker unreachable: {e}") from e

    audit_svc.log_event(
        db,
        event_type="device_command",
        summary=f"MQTT command {body.action} → {external_id} by {user.username}",
        detail={"external_id": external_id, "action": body.action},
        actor=user.username,
    )
    db.commit()
    return {"ok": True, "topic": f"ims/device/{external_id}/cmd", "action": body.action}
