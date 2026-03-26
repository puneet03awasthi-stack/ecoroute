import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Integer, Numeric, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    driver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("drivers.id"), nullable=False
    )
    cluster_id: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active")

    # Route optimization output stored as JSON
    optimized_route: Mapped[dict | None] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    driver = relationship("Driver", back_populates="assignments")
    order_links = relationship("AssignmentOrder", back_populates="assignment")

    __table_args__ = (
        CheckConstraint(
            "status IN ('active','completed','cancelled')",
            name="ck_assignment_status",
        ),
    )


class AssignmentOrder(Base):
    __tablename__ = "assignment_orders"

    assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assignments.id"), primary_key=True
    )
    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("orders.id"), primary_key=True
    )
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    predicted_eta_minutes: Mapped[float | None] = mapped_column(Numeric(6, 1))
    actual_arrival_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    assignment = relationship("Assignment", back_populates="order_links")
    order = relationship("Order")
