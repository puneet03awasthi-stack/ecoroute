"""
Distance calculation utilities.

Uses Haversine formula for great-circle distance between GPS coordinates.
Optionally calls OSRM for real road distances.
"""

import math
import numpy as np
import requests
from typing import Optional

EARTH_RADIUS_M = 6_371_000  # meters


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Calculate great-circle distance between two points on Earth.

    Uses the Haversine formula which accounts for Earth's curvature.
    Returns distance in meters.

    Why Haversine over Euclidean:
        Euclidean distance on lat/lng is meaningless — 1 degree of longitude
        varies from ~111km at the equator to 0km at the poles.
        Haversine gives the true surface distance.
    """
    lat1, lng1, lat2, lng2 = map(math.radians, [lat1, lng1, lat2, lng2])

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    return EARTH_RADIUS_M * c


def build_distance_matrix(
    points: list[tuple[float, float]],
    road_factor: float = 1.3,
    osrm_base_url: Optional[str] = None,
) -> np.ndarray:
    """
    Build an NxN distance matrix between all points.

    Args:
        points: List of (lat, lng) tuples
        road_factor: Multiplier to estimate road distance from straight-line.
                     Typical urban value is 1.3 (Manhattan-like grid adds ~30%).
        osrm_base_url: If provided, use OSRM Table API for real road distances.
                       Falls back to Haversine * road_factor if OSRM fails.

    Returns:
        NxN numpy array of distances in meters.
    """
    n = len(points)

    # Try OSRM first if available
    if osrm_base_url:
        try:
            matrix = _osrm_distance_matrix(points, osrm_base_url)
            if matrix is not None:
                return matrix
        except Exception:
            pass  # Fall through to Haversine

    # Fallback: Haversine * road circuity factor
    matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            dist = haversine(points[i][0], points[i][1], points[j][0], points[j][1])
            road_dist = dist * road_factor
            matrix[i][j] = road_dist
            matrix[j][i] = road_dist

    return matrix


def _osrm_distance_matrix(
    points: list[tuple[float, float]], base_url: str
) -> Optional[np.ndarray]:
    """
    Use OSRM Table API to get road distances.

    OSRM /table/v1/driving/ endpoint returns a matrix of travel durations.
    We use distances (annotations=distance) for route optimization.

    The public OSRM demo server is free but rate-limited.
    """
    # OSRM expects lng,lat order (not lat,lng)
    coords = ";".join(f"{lng},{lat}" for lat, lng in points)
    url = f"{base_url}/table/v1/driving/{coords}?annotations=distance"

    response = requests.get(url, timeout=10)
    if response.status_code != 200:
        return None

    data = response.json()
    if data.get("code") != "Ok":
        return None

    return np.array(data["distances"])


class DistanceCalculator:
    """Facade for distance calculations with OSRM fallback."""

    def __init__(self, osrm_base_url: Optional[str] = None, road_factor: float = 1.3):
        self.osrm_base_url = osrm_base_url
        self.road_factor = road_factor

    def get_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Get distance between two points in meters."""
        return haversine(lat1, lng1, lat2, lng2) * self.road_factor

    def get_matrix(self, points: list[tuple[float, float]]) -> np.ndarray:
        """Get NxN distance matrix for a list of (lat, lng) points."""
        return build_distance_matrix(points, self.road_factor, self.osrm_base_url)
