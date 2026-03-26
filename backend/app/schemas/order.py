from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    customer_name: str = Field(..., max_length=100)
    customer_phone: str | None = Field(None, max_length=20)
    pickup_address: str
    pickup_lat: float = Field(..., ge=-90, le=90)
    pickup_lng: float = Field(..., ge=-180, le=180)
    dropoff_address: str
    dropoff_lat: float = Field(..., ge=-90, le=90)
    dropoff_lng: float = Field(..., ge=-180, le=180)
    package_weight_kg: float = Field(1.0, gt=0)
    priority: int = Field(0, ge=0, le=2)


class OrderResponse(BaseModel):
    id: UUID
    customer_name: str
    customer_phone: str | None
    pickup_address: str
    pickup_lat: float
    pickup_lng: float
    dropoff_address: str
    dropoff_lat: float
    dropoff_lng: float
    package_weight_kg: float
    priority: int
    status: str
    created_at: datetime
    assigned_at: datetime | None
    picked_up_at: datetime | None
    delivered_at: datetime | None

    model_config = {"from_attributes": True}


class OrderStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|assigned|in_transit|delivered|cancelled)$")
