from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Alarm, Device, TelemetryReading, Zone


def _has_active_alarm(session: Session, *, device_id: int, level: str) -> bool:
    row = session.execute(
        select(Alarm.id).where(
            Alarm.device_id == device_id,
            Alarm.level == level,
            Alarm.status == "active",
        )
    ).first()
    return row is not None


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
        session.add(
            Alarm(
                device_id=device.id,
                zone_id=zone.id,
                level="critical",
                status="active",
                message=msg or "Critical condition (policy)",
            )
        )
        return

    if (
        warning
        and not critical
        and not _has_active_alarm(session, device_id=device.id, level="warning")
    ):
        session.add(
            Alarm(
                device_id=device.id,
                zone_id=zone.id,
                level="warning",
                status="active",
                message=msg or "Warning condition (policy)",
            )
        )
