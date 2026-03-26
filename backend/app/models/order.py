import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Numeric, SmallInteger, DateTime, Text, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    customer_name: Mapped[str] = mapped_column(String(100), nullable=False)
    customer_phone: Mapped[str | None] = mapped_column(String(20))

    # Pickup location
    pickup_address: Mapped[str] = mapped_column(Text, nullable=False)
    pickup_lat: Mapped[float] = mapped_column(Numeric(9, 6), nullable=False)
    pickup_lng: Mapped[float] = mapped_column(Numeric(9, 6), nullable=False)

    # Dropoff location
    dropoff_address: Mapped[str] = mapped_column(Text, nullable=False)
    dropoff_lat: Mapped[float] = mapped_column(Numeric(9, 6), nullable=False)
    dropoff_lng: Mapped[float] = mapped_column(Numeric(9, 6), nullable=False)

    # Order metadata
    package_weight_kg: Mapped[float] = mapped_column(Numeric(6, 2), default=1.0)
    priority: Mapped[int] = mapped_column(SmallInteger, default=0)
    status: Mapped[str] = mapped_column(String(20), default="pending")

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("priority BETWEEN 0 AND 2", name="ck_order_priority"),
        CheckConstraint(
            "status IN ('pending','assigned','in_transit','delivered','cancelled')",
            name="ck_order_status",
        ),
    )
