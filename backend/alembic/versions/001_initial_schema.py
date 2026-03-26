"""Initial schema — create all tables

Revision ID: 001
Revises: None
Create Date: 2026-03-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drivers table
    op.create_table(
        "drivers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("phone", sa.String(20)),
        sa.Column("vehicle_type", sa.String(20), default="van"),
        sa.Column("capacity_kg", sa.Numeric(6, 2), default=50.0),
        sa.Column("current_lat", sa.Numeric(9, 6)),
        sa.Column("current_lng", sa.Numeric(9, 6)),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "vehicle_type IN ('bike', 'van', 'truck')",
            name="ck_driver_vehicle_type",
        ),
    )

    # Orders table
    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("customer_name", sa.String(100), nullable=False),
        sa.Column("customer_phone", sa.String(20)),
        sa.Column("pickup_address", sa.Text, nullable=False),
        sa.Column("pickup_lat", sa.Numeric(9, 6), nullable=False),
        sa.Column("pickup_lng", sa.Numeric(9, 6), nullable=False),
        sa.Column("dropoff_address", sa.Text, nullable=False),
        sa.Column("dropoff_lat", sa.Numeric(9, 6), nullable=False),
        sa.Column("dropoff_lng", sa.Numeric(9, 6), nullable=False),
        sa.Column("package_weight_kg", sa.Numeric(6, 2), default=1.0),
        sa.Column("priority", sa.SmallInteger, default=0),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("assigned_at", sa.DateTime(timezone=True)),
        sa.Column("picked_up_at", sa.DateTime(timezone=True)),
        sa.Column("delivered_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("priority BETWEEN 0 AND 2", name="ck_order_priority"),
        sa.CheckConstraint(
            "status IN ('pending','assigned','in_transit','delivered','cancelled')",
            name="ck_order_status",
        ),
    )
    op.create_index("idx_orders_status", "orders", ["status"])

    # Assignments table
    op.create_table(
        "assignments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("driver_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("drivers.id"), nullable=False),
        sa.Column("cluster_id", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), default="active"),
        sa.Column("optimized_route", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "status IN ('active','completed','cancelled')",
            name="ck_assignment_status",
        ),
    )
    op.create_index("idx_assignments_driver", "assignments", ["driver_id"])
    op.create_index("idx_assignments_status", "assignments", ["status"])

    # Assignment-Orders junction table
    op.create_table(
        "assignment_orders",
        sa.Column("assignment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("assignments.id"), primary_key=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id"), primary_key=True),
        sa.Column("sequence_number", sa.Integer, nullable=False),
        sa.Column("predicted_eta_minutes", sa.Numeric(6, 1)),
        sa.Column("actual_arrival_at", sa.DateTime(timezone=True)),
    )

    # ML Models metadata table
    op.create_table(
        "ml_models",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("model_type", sa.String(50), nullable=False),
        sa.Column("version", sa.String(20), nullable=False),
        sa.Column("metrics", postgresql.JSONB),
        sa.Column("file_path", sa.String(255)),
        sa.Column("trained_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("is_active", sa.Boolean, default=False),
    )


def downgrade() -> None:
    op.drop_table("ml_models")
    op.drop_table("assignment_orders")
    op.drop_table("assignments")
    op.drop_table("orders")
    op.drop_table("drivers")
