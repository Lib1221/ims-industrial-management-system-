from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Alarm, Device, TelemetryReading, Zone
from app.services import rules


def get_or_create_zone(session: Session, slug: str, name: str | None = None) -> Zone:
    z = session.execute(select(Zone).where(Zone.slug == slug)).scalar_one_or_none()
    if z:
        return z
    z = Zone(slug=slug, name=name or slug.replace("-", " ").title())
    session.add(z)
    session.flush()
    return z


def get_or_create_device(session: Session, zone: Zone, external_id: str, label: str | None) -> Device:
    d = session.execute(select(Device).where(Device.external_id == external_id)).scalar_one_or_none()
    if d:
        if d.zone_id != zone.id:
            d.zone_id = zone.id
        if label and not d.label:
            d.label = label
        return d
    d = Device(zone_id=zone.id, external_id=external_id, label=label)
    session.add(d)
    session.flush()
    return d


def ingest_telemetry(
    session: Session,
    *,
    device_external_id: str,
    zone_slug: str,
    temperature_c: float | None,
    smoke_ppm: float | None,
    flame: bool | None,
    payload: dict | None = None,
) -> TelemetryReading:
    zone = get_or_create_zone(session, zone_slug)
    device = get_or_create_device(session, zone, device_external_id, label=device_external_id)

    reading = TelemetryReading(
        device_id=device.id,
        recorded_at=datetime.now(timezone.utc),
        temperature_c=temperature_c,
        smoke_ppm=smoke_ppm,
        flame=flame,
        payload=payload,
    )
    session.add(reading)
    device.last_seen_at = datetime.now(timezone.utc)
    session.flush()

    rules.evaluate_and_raise_alarms(session, device=device, zone=zone, reading=reading)
    return reading


def seed_demo_if_empty(session: Session) -> bool:
    """Returns True if seed ran."""
    n = session.execute(select(func.count()).select_from(Zone)).scalar_one()
    if n and n > 0:
        return False

    z1 = Zone(slug="zone-a", name="Production floor A", description="Assembly & machining")
    z2 = Zone(slug="zone-b", name="Storage B", description="Flammable materials storage")
    session.add_all([z1, z2])
    session.flush()

    session.add_all(
        [
            Device(zone_id=z1.id, external_id="esp32-001", label="Sensor pack A1"),
            Device(zone_id=z1.id, external_id="esp32-002", label="Sensor pack A2"),
            Device(zone_id=z2.id, external_id="esp32-003", label="Sensor pack B1"),
        ]
    )
    return True
