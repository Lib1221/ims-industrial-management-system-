from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.device import Device


class TelemetryReading(Base):
    __tablename__ = "telemetry_readings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    temperature_c: Mapped[float | None] = mapped_column(Float(), nullable=True)
    smoke_ppm: Mapped[float | None] = mapped_column(Float(), nullable=True)
    flame: Mapped[bool | None] = mapped_column(Boolean(), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON(), nullable=True)

    device: Mapped["Device"] = relationship(back_populates="readings")
