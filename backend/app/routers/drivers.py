from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.driver import Driver
from app.schemas.driver import DriverCreate, DriverResponse, DriverLocationUpdate

router = APIRouter(prefix="/api/v1/drivers", tags=["Drivers"])


@router.post("/", response_model=DriverResponse, status_code=201)
def create_driver(driver_data: DriverCreate, db: Session = Depends(get_db)):
    """Register a new driver."""
    existing = db.query(Driver).filter(Driver.email == driver_data.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Driver with this email already exists")

    driver = Driver(**driver_data.model_dump())
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return driver


@router.get("/", response_model=list[DriverResponse])
def list_drivers(
    active_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    """List all drivers, optionally filtering by active status."""
    query = db.query(Driver)
    if active_only:
        query = query.filter(Driver.is_active == True)
    return query.order_by(Driver.name).all()


@router.get("/{driver_id}", response_model=DriverResponse)
def get_driver(driver_id: UUID, db: Session = Depends(get_db)):
    """Get a single driver by ID."""
    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    return driver


@router.patch("/{driver_id}/location", response_model=DriverResponse)
def update_driver_location(
    driver_id: UUID,
    location: DriverLocationUpdate,
    db: Session = Depends(get_db),
):
    """Update a driver's current GPS location."""
    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    driver.current_lat = location.lat
    driver.current_lng = location.lng
    driver.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(driver)
    return driver


@router.patch("/{driver_id}/toggle-active", response_model=DriverResponse)
def toggle_driver_active(driver_id: UUID, db: Session = Depends(get_db)):
    """Toggle driver active/inactive status."""
    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    driver.is_active = not driver.is_active
    driver.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(driver)
    return driver
