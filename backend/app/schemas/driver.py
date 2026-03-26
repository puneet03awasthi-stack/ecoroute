from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, EmailStr


class DriverCreate(BaseModel):
    name: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    phone: str | None = Field(None, max_length=20)
    vehicle_type: str = Field("van", pattern="^(bike|van|truck)$")
    capacity_kg: float = Field(50.0, gt=0)
    current_lat: float | None = Field(None, ge=-90, le=90)
    current_lng: float | None = Field(None, ge=-180, le=180)


class DriverResponse(BaseModel):
    id: UUID
    name: str
    email: str
    phone: str | None
    vehicle_type: str
    capacity_kg: float
    current_lat: float | None
    current_lng: float | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DriverLocationUpdate(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
