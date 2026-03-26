"""
Delivery Clustering using K-Means.

Groups geographically close orders so each driver gets a cluster
of nearby deliveries instead of scattered ones.

KEY DESIGN DECISION (ADR-003):
    K-Means minimizes Euclidean distance. But Euclidean distance on raw
    lat/lng is incorrect because longitude degrees shrink toward the poles.

    At latitude L, 1 degree of longitude = cos(L) * 111km
    But 1 degree of latitude = always ~111km

    Without correction, clusters will be elongated in the east-west direction.

    Fix: Scale longitude by cos(mean_latitude) before clustering.
    This converts to approximate Cartesian coordinates (valid for city-scale).
"""

import math
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from dataclasses import dataclass


@dataclass
class ClusterResult:
    labels: list[int]  # Cluster label for each order
    centroids: list[tuple[float, float]]  # (lat, lng) of each centroid
    silhouette: float  # Clustering quality metric (-1 to 1, higher is better)
    inertia: float  # Sum of squared distances to nearest centroid


class DeliveryClusterer:
    """
    Clusters delivery locations using K-Means with coordinate correction.

    Usage:
        clusterer = DeliveryClusterer()
        result = clusterer.cluster(locations, k=3)
        # result.labels[i] = cluster index for location i
    """

    def __init__(self, random_state: int = 42):
        self.random_state = random_state

    def cluster(
        self, locations: list[tuple[float, float]], k: int
    ) -> ClusterResult:
        """
        Cluster delivery locations into k groups.

        Args:
            locations: List of (lat, lng) tuples — order pickup/dropoff midpoints
            k: Number of clusters (typically = number of available drivers)

        Returns:
            ClusterResult with labels, centroids, and quality metrics.
        """
        if len(locations) <= k:
            # Fewer orders than drivers — assign one per driver
            labels = list(range(len(locations)))
            centroids = list(locations)
            return ClusterResult(
                labels=labels, centroids=centroids, silhouette=1.0, inertia=0.0
            )

        coords = np.array(locations)
        corrected = self._correct_coordinates(coords)

        kmeans = KMeans(
            n_clusters=k,
            random_state=self.random_state,
            n_init=10,  # Run 10 times with different seeds, pick best
        )
        kmeans.fit(corrected)

        labels = kmeans.labels_.tolist()

        # Convert centroids back to lat/lng
        centroids = self._uncorrect_centroids(kmeans.cluster_centers_, coords)

        # Silhouette score: measures how similar each point is to its own
        # cluster vs neighboring clusters. Range [-1, 1]. > 0.5 is good.
        sil_score = silhouette_score(corrected, labels) if k > 1 else 1.0

        return ClusterResult(
            labels=labels,
            centroids=centroids,
            silhouette=round(sil_score, 4),
            inertia=round(kmeans.inertia_, 2),
        )

    def _correct_coordinates(self, coords: np.ndarray) -> np.ndarray:
        """
        Apply longitude scaling to approximate Cartesian coordinates.

        Multiplies longitude by cos(mean_latitude) so that 1 unit in both
        axes represents approximately the same distance on Earth's surface.
        """
        mean_lat = np.radians(np.mean(coords[:, 0]))
        corrected = coords.copy()
        corrected[:, 1] = corrected[:, 1] * math.cos(mean_lat)
        return corrected

    def _uncorrect_centroids(
        self, centroids: np.ndarray, original_coords: np.ndarray
    ) -> list[tuple[float, float]]:
        """Reverse the coordinate correction for centroid lat/lng."""
        mean_lat = np.radians(np.mean(original_coords[:, 0]))
        result = []
        for c in centroids:
            lat = c[0]
            lng = c[1] / math.cos(mean_lat)
            result.append((round(lat, 6), round(lng, 6)))
        return result
