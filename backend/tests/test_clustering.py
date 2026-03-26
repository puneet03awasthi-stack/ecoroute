"""Tests for K-Means delivery clustering."""

import pytest
from ml_engine.clustering import DeliveryClusterer


class TestDeliveryClusterer:
    """Test clustering with coordinate correction."""

    def setup_method(self):
        self.clusterer = DeliveryClusterer(random_state=42)

    def test_basic_clustering(self):
        """Should correctly cluster clearly separated groups."""
        # Two clearly separated clusters in Kanpur
        locations = [
            # Cluster 1: North Kanpur
            (26.49, 80.33),
            (26.50, 80.34),
            (26.48, 80.32),
            # Cluster 2: South Kanpur
            (26.42, 80.35),
            (26.41, 80.36),
            (26.43, 80.34),
        ]

        result = self.clusterer.cluster(locations, k=2)

        assert len(result.labels) == 6
        assert set(result.labels) == {0, 1}
        # Points in the same geographic group should share a cluster
        assert result.labels[0] == result.labels[1] == result.labels[2]
        assert result.labels[3] == result.labels[4] == result.labels[5]
        assert result.labels[0] != result.labels[3]

    def test_silhouette_score_range(self):
        """Silhouette score should be between -1 and 1."""
        locations = [
            (26.49, 80.33), (26.50, 80.34),
            (26.42, 80.35), (26.41, 80.36),
        ]
        result = self.clusterer.cluster(locations, k=2)
        assert -1.0 <= result.silhouette <= 1.0

    def test_good_silhouette_for_separated_clusters(self):
        """Well-separated clusters should have high silhouette score."""
        locations = [
            (26.49, 80.20), (26.50, 80.21), (26.48, 80.19),
            (26.42, 80.50), (26.41, 80.51), (26.43, 80.49),
        ]
        result = self.clusterer.cluster(locations, k=2)
        assert result.silhouette > 0.5

    def test_fewer_orders_than_drivers(self):
        """When orders < k, each order gets its own cluster."""
        locations = [(26.45, 80.33), (26.46, 80.34)]
        result = self.clusterer.cluster(locations, k=5)
        assert len(result.labels) == 2
        assert result.silhouette == 1.0

    def test_single_order(self):
        """Single order should work without error."""
        locations = [(26.45, 80.33)]
        result = self.clusterer.cluster(locations, k=1)
        assert result.labels == [0]

    def test_centroids_count_matches_k(self):
        """Number of centroids should equal k."""
        locations = [
            (26.49, 80.33), (26.50, 80.34),
            (26.42, 80.35), (26.41, 80.36),
            (26.46, 80.30), (26.47, 80.31),
        ]
        result = self.clusterer.cluster(locations, k=3)
        assert len(result.centroids) == 3

    def test_centroids_within_data_range(self):
        """Centroids should be within the bounding box of input points."""
        locations = [
            (26.40, 80.30), (26.50, 80.40),
            (26.42, 80.32), (26.48, 80.38),
        ]
        result = self.clusterer.cluster(locations, k=2)
        for lat, lng in result.centroids:
            assert 26.39 <= lat <= 26.51
            assert 80.29 <= lng <= 80.41

    def test_deterministic_with_same_seed(self):
        """Same random_state should produce identical results."""
        locations = [
            (26.49, 80.33), (26.50, 80.34),
            (26.42, 80.35), (26.41, 80.36),
        ]
        r1 = self.clusterer.cluster(locations, k=2)
        r2 = self.clusterer.cluster(locations, k=2)
        assert r1.labels == r2.labels
        assert r1.silhouette == r2.silhouette

    def test_inertia_is_non_negative(self):
        """Inertia (sum of squared distances) should be >= 0."""
        locations = [
            (26.49, 80.33), (26.50, 80.34),
            (26.42, 80.35), (26.41, 80.36),
        ]
        result = self.clusterer.cluster(locations, k=2)
        assert result.inertia >= 0
