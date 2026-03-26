from uuid import UUID

from pydantic import BaseModel


class Waypoint(BaseModel):
    order_id: str
    sequence: int
    type: str  # "pickup" or "dropoff"
    lat: float
    lng: float
    address: str
    eta_minutes: float | None = None


class RouteResult(BaseModel):
    total_distance_m: float
    total_eta_minutes: float
    waypoints: list[Waypoint]


class AssignmentResult(BaseModel):
    driver_id: str
    driver_name: str
    cluster_id: int
    order_ids: list[str]
    route: RouteResult


class ClusteringMetrics(BaseModel):
    k: int
    silhouette_score: float
    inertia: float


class ETAMetrics(BaseModel):
    version: str
    mae: float
    r2: float
    n_samples: int


class MLMetadata(BaseModel):
    clustering: ClusteringMetrics
    eta_model: ETAMetrics | None = None


class OptimizationResponse(BaseModel):
    assignments: list[AssignmentResult]
    ml_metadata: MLMetadata
