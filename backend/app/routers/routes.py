from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.assignment import Assignment
from app.services.assignment_service import AssignmentService
from app.config import settings

router = APIRouter(prefix="/api/v1/routes", tags=["Routes & Optimization"])

# Initialize service (singleton for the app lifetime)
_service = AssignmentService(osrm_base_url=settings.OSRM_BASE_URL)


@router.post("/optimize")
def optimize_routes(db: Session = Depends(get_db)):
    """
    Trigger the full optimization pipeline.

    1. Clusters pending orders using K-Means
    2. Assigns clusters to nearest available drivers
    3. Optimizes route within each cluster (NN + 2-opt)
    4. Predicts ETA for each delivery leg (Ridge Regression)

    Returns assignments with routes and ML metadata.
    """
    try:
        result = _service.optimize(db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {
        "assignments": result.assignments,
        "ml_metadata": {
            "clustering": result.clustering_metrics,
            "eta_model": result.eta_metrics,
        },
    }


@router.get("/assignments/{driver_id}")
def get_driver_assignment(driver_id: UUID, db: Session = Depends(get_db)):
    """Get the current active assignment for a driver."""
    assignment = (
        db.query(Assignment)
        .filter(Assignment.driver_id == driver_id, Assignment.status == "active")
        .order_by(Assignment.created_at.desc())
        .first()
    )

    if not assignment:
        raise HTTPException(status_code=404, detail="No active assignment for this driver")

    return {
        "id": str(assignment.id),
        "driver_id": str(assignment.driver_id),
        "cluster_id": assignment.cluster_id,
        "status": assignment.status,
        "route": assignment.optimized_route,
        "created_at": assignment.created_at.isoformat(),
    }


@router.get("/assignments")
def list_assignments(
    status: str | None = None,
    db: Session = Depends(get_db),
):
    """List all assignments, optionally filtered by status."""
    query = db.query(Assignment)
    if status:
        query = query.filter(Assignment.status == status)
    assignments = query.order_by(Assignment.created_at.desc()).all()

    return [
        {
            "id": str(a.id),
            "driver_id": str(a.driver_id),
            "cluster_id": a.cluster_id,
            "status": a.status,
            "route": a.optimized_route,
            "created_at": a.created_at.isoformat(),
        }
        for a in assignments
    ]
