import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Boolean, Numeric, DateTime, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geography

from app.database import Base


class Driver(Base):
    __tablename__ = "drivers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    vehicle_type: Mapped[str] = mapped_column(
        String(20), default="van"
    )
    capacity_kg: Mapped[float] = mapped_column(Numeric(6, 2), default=50.0)
    current_lat: Mapped[float | None] = mapped_column(Numeric(9, 6))
    current_lng: Mapped[float | None] = mapped_column(Numeric(9, 6))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    assignments = relationship("Assignment", back_populates="driver")

    __table_args__ = (
        CheckConstraint(
            "vehicle_type IN ('bike', 'van', 'truck')",
            name="ck_driver_vehicle_type",
        ),
    )
