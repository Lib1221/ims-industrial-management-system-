from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Alarm, Device, TelemetryReading, Zone
from app.services import audit as audit_svc
from app.services import notifications as notify_svc


def _has_active_alarm(session: Session, *, device_id: int, level: str) -> bool:
    row = session.execute(
        select(Alarm.id).where(
            Alarm.device_id == device_id,
            Alarm.level == level,
            Alarm.status == "active",
        )
    ).first()
    return row is not None


def _emit_alarm(
    session: Session,
    *,
    device: Device,
    zone: Zone,
    level: str,
    msg: str,
) -> Alarm:
    al = Alarm(
        device_id=device.id,
        zone_id=zone.id,
        level=level,
        status="active",
        message=msg or f"{level} condition (policy)",
    )
    session.add(al)
    session.flush()

    audit_svc.log_event(
        session,
        event_type=f"alarm_{level}",
        summary=f"{level.upper()} alarm · {zone.slug} · {device.external_id}",
        detail={
            "alarm_id": al.id,
            "zone_slug": zone.slug,
            "device_external_id": device.external_id,
            "message": al.message,
        },
    )

    if level == "critical":
        notify_svc.send_critical_alarm_notice(
            zone_slug=zone.slug,
            device_external_id=device.external_id,
            alarm_message=al.message,
            alarm_id=al.id,
        )

    return al


def evaluate_and_raise_alarms(
    session: Session,
    *,
    device: Device,
    zone: Zone,
    reading: TelemetryReading,
) -> None:
    """Multi-sensor fusion with deduplication while an alarm stays active."""
    temp = reading.temperature_c
    smoke = reading.smoke_ppm
    flame = reading.flame

    critical = False
    warning = False
    parts: list[str] = []

    if flame is True:
        critical = True
        parts.append("flame detected")

    if smoke is not None:
        if smoke >= settings.rule_smoke_critical_ppm:
            if settings.rule_require_smoke_and_temp_for_critical:
                if temp is not None and temp >= settings.rule_temp_critical_c:
                    critical = True
                    parts.append(f"smoke {smoke:.0f} ppm + temp {temp:.1f} °C")
            else:
                critical = True
                parts.append(f"smoke {smoke:.0f} ppm (critical)")
        elif smoke >= settings.rule_smoke_warning_ppm:
            warning = True
            parts.append(f"smoke {smoke:.0f} ppm (warning)")

    if temp is not None and temp >= settings.rule_temp_critical_c:
        if smoke is not None and smoke >= settings.rule_smoke_warning_ppm:
            if not critical:
                critical = True
                parts.append(f"temperature {temp:.1f} °C with smoke context")
        elif flame is True and not critical:
            critical = True
            parts.append(f"temperature {temp:.1f} °C with flame context")

    if temp is not None and settings.rule_temp_warning_c <= temp < settings.rule_temp_critical_c:
        if smoke is not None and smoke >= settings.rule_smoke_warning_ppm:
            warning = True
            parts.append(f"temperature {temp:.1f} °C (warning)")

    msg = "; ".join(dict.fromkeys(parts))

    if critical and not _has_active_alarm(session, device_id=device.id, level="critical"):
        _emit_alarm(session, device=device, zone=zone, level="critical", msg=msg or "Critical condition (policy)")
        return

    if (
        warning
        and not critical
        and not _has_active_alarm(session, device_id=device.id, level="warning")
    ):
        _emit_alarm(session, device=device, zone=zone, level="warning", msg=msg or "Warning condition (policy)")
