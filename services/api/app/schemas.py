from datetime import datetime

from pydantic import BaseModel, Field


class ZoneOut(BaseModel):
    id: int
    slug: str
    name: str
    description: str | None = None
    device_count: int = 0

    model_config = {"from_attributes": True}


class DeviceOut(BaseModel):
    id: int
    zone_id: int
    external_id: str
    label: str | None
    last_seen_at: datetime | None = None

    model_config = {"from_attributes": True}


class DeviceListItemOut(BaseModel):
    id: int
    zone_slug: str
    external_id: str
    label: str | None
    last_seen_at: datetime | None = None

    model_config = {"from_attributes": True}


class TelemetryIn(BaseModel):
    device_id: str = Field(..., description="Hardware id e.g. esp32-001")
    zone_id: str = Field(..., description="Zone slug e.g. zone-a")
    temperature_c: float | None = None
    smoke_ppm: float | None = None
    flame: bool | None = None


class TelemetryReadingOut(BaseModel):
    id: int
    device_id: int
    external_id: str
    zone_slug: str
    recorded_at: datetime
    temperature_c: float | None
    smoke_ppm: float | None
    flame: bool | None


class AlarmOut(BaseModel):
    id: int
    zone_id: int
    device_id: int
    external_id: str
    zone_slug: str
    level: str
    status: str
    message: str
    created_at: datetime
    acknowledged_at: datetime | None


class AlarmAckBody(BaseModel):
    operator: str | None = Field(None, description="Optional operator id or name for audit")


class OverviewOut(BaseModel):
    zones: int
    devices: int
    readings_last_hour: int
    active_alarms: int


class AuditOut(BaseModel):
    id: int
    event_type: str
    summary: str
    detail: dict | None
    actor: str | None
    created_at: datetime


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class UserPublic(BaseModel):
    id: int
    username: str
    role: str


class DeviceCommandIn(BaseModel):
    """Payload published to MQTT topic ims/device/{external_id}/cmd — coordinate action strings with ECE."""

    action: str = Field(
        ...,
        min_length=1,
        max_length=64,
        examples=["extinguisher_arm", "extinguisher_release", "relay_test"],
    )
