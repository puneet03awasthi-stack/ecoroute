"""Tests for distance calculation utilities."""

import numpy as np
import pytest
from ml_engine.distance_matrix import haversine, build_distance_matrix, DistanceCalculator


class TestHaversine:
    """Test the Haversine great-circle distance formula."""

    def test_same_point_returns_zero(self):
        """Distance from a point to itself should be 0."""
        dist = haversine(26.4499, 80.3319, 26.4499, 80.3319)
        assert dist == 0.0

    def test_known_distance_kanpur_lucknow(self):
        """Kanpur to Lucknow is approximately 80km straight line."""
        # Kanpur: 26.4499, 80.3319
        # Lucknow: 26.8467, 80.9462
        dist = haversine(26.4499, 80.3319, 26.8467, 80.9462)
        assert 75_000 < dist < 85_000  # ~80 km in meters

    def test_symmetry(self):
        """Distance A→B should equal distance B→A."""
        d1 = haversine(26.45, 80.33, 26.85, 80.95)
        d2 = haversine(26.85, 80.95, 26.45, 80.33)
        assert abs(d1 - d2) < 0.01  # Sub-centimeter precision

    def test_short_distance_within_city(self):
        """Two points ~2km apart within Kanpur."""
        # HBTU to Kanpur Central: ~2.3 km
        dist = haversine(26.4499, 80.3319, 26.4535, 80.3507)
        assert 1_500 < dist < 3_000

    def test_equator_one_degree_longitude(self):
        """At the equator, 1 degree of longitude ≈ 111 km."""
        dist = haversine(0, 0, 0, 1)
        assert 110_000 < dist < 112_000


class TestDistanceMatrix:
    """Test distance matrix construction."""

    def test_matrix_shape(self):
        """Matrix should be NxN for N points."""
        points = [(26.45, 80.33), (26.46, 80.34), (26.47, 80.35)]
        matrix = build_distance_matrix(points)
        assert matrix.shape == (3, 3)

    def test_diagonal_is_zero(self):
        """Distance from each point to itself should be 0."""
        points = [(26.45, 80.33), (26.46, 80.34)]
        matrix = build_distance_matrix(points)
        assert matrix[0][0] == 0.0
        assert matrix[1][1] == 0.0

    def test_symmetry(self):
        """Matrix should be symmetric."""
        points = [(26.45, 80.33), (26.46, 80.34), (26.47, 80.35)]
        matrix = build_distance_matrix(points)
        np.testing.assert_array_almost_equal(matrix, matrix.T)

    def test_road_factor_applied(self):
        """Road factor should multiply straight-line distances."""
        points = [(26.45, 80.33), (26.46, 80.34)]
        matrix_1 = build_distance_matrix(points, road_factor=1.0)
        matrix_13 = build_distance_matrix(points, road_factor=1.3)
        np.testing.assert_array_almost_equal(matrix_13, matrix_1 * 1.3)

    def test_single_point(self):
        """Single point should give 1x1 zero matrix."""
        matrix = build_distance_matrix([(26.45, 80.33)])
        assert matrix.shape == (1, 1)
        assert matrix[0][0] == 0.0


class TestDistanceCalculator:
    """Test the DistanceCalculator facade."""

    def test_get_distance(self):
        calc = DistanceCalculator(road_factor=1.3)
        dist = calc.get_distance(26.45, 80.33, 26.46, 80.34)
        assert dist > 0

    def test_get_matrix(self):
        calc = DistanceCalculator(road_factor=1.3)
        points = [(26.45, 80.33), (26.46, 80.34)]
        matrix = calc.get_matrix(points)
        assert matrix.shape == (2, 2)
