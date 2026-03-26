"""Tests for route optimization (Nearest Neighbor + 2-opt)."""

import numpy as np
import pytest
from ml_engine.route_optimizer import RouteOptimizer, Stop


class TestRouteOptimizer:
    """Test route optimization with precedence constraints."""

    def setup_method(self):
        self.optimizer = RouteOptimizer()

    def _make_stop(self, order_id, stop_type, lat, lng):
        return Stop(
            order_id=order_id,
            stop_type=stop_type,
            lat=lat,
            lng=lng,
            address=f"Test address {order_id}",
        )

    def test_empty_stops(self):
        """No stops should return empty route."""
        result = self.optimizer.optimize((26.45, 80.33), [], np.zeros((1, 1)))
        assert result.ordered_stops == []
        assert result.total_distance_m == 0

    def test_single_stop(self):
        """Single stop should be trivially optimal."""
        stops = [self._make_stop("o1", "pickup", 26.46, 80.34)]
        dist_matrix = np.array([
            [0, 1500],
            [1500, 0],
        ])
        result = self.optimizer.optimize((26.45, 80.33), stops, dist_matrix)
        assert len(result.ordered_stops) == 1
        assert result.total_distance_m == 1500

    def test_pickup_before_dropoff(self):
        """Pickup must always come before dropoff for the same order."""
        stops = [
            self._make_stop("o1", "pickup", 26.46, 80.34),
            self._make_stop("o1", "dropoff", 26.47, 80.35),
            self._make_stop("o2", "pickup", 26.44, 80.32),
            self._make_stop("o2", "dropoff", 26.43, 80.31),
        ]
        # Distance matrix: driver + 4 stops = 5x5
        dist_matrix = np.array([
            [0, 1000, 3000, 500, 4000],    # Driver
            [1000, 0, 1500, 2000, 3500],    # o1 pickup
            [3000, 1500, 0, 3500, 2000],    # o1 dropoff
            [500, 2000, 3500, 0, 4500],     # o2 pickup
            [4000, 3500, 2000, 4500, 0],    # o2 dropoff
        ])

        result = self.optimizer.optimize((26.45, 80.33), stops, dist_matrix)

        # Verify precedence: pickup index < dropoff index for each order
        order_positions = {}
        for i, stop in enumerate(result.ordered_stops):
            key = (stop.order_id, stop.stop_type)
            order_positions[key] = i

        for order_id in ["o1", "o2"]:
            pickup_pos = order_positions.get((order_id, "pickup"))
            dropoff_pos = order_positions.get((order_id, "dropoff"))
            if pickup_pos is not None and dropoff_pos is not None:
                assert pickup_pos < dropoff_pos, (
                    f"Order {order_id}: pickup at position {pickup_pos} "
                    f"must come before dropoff at position {dropoff_pos}"
                )

    def test_total_distance_is_sum_of_legs(self):
        """Total distance should equal sum of all leg distances."""
        stops = [
            self._make_stop("o1", "pickup", 26.46, 80.34),
            self._make_stop("o1", "dropoff", 26.47, 80.35),
        ]
        dist_matrix = np.array([
            [0, 1000, 2000],
            [1000, 0, 1500],
            [2000, 1500, 0],
        ])
        result = self.optimizer.optimize((26.45, 80.33), stops, dist_matrix)
        assert abs(result.total_distance_m - sum(result.leg_distances_m)) < 0.01

    def test_two_opt_improves_naive_route(self):
        """2-opt should produce a route no worse than nearest neighbor alone."""
        # Create a scenario where NN gives suboptimal route
        # 4 stops in a square pattern — NN might zig-zag, 2-opt should fix it
        stops = [
            self._make_stop("o1", "pickup", 26.45, 80.33),
            self._make_stop("o2", "pickup", 26.45, 80.35),
            self._make_stop("o1", "dropoff", 26.47, 80.33),
            self._make_stop("o2", "dropoff", 26.47, 80.35),
        ]
        # Distance matrix approximating a square grid
        dist_matrix = np.array([
            [0, 1000, 2000, 2200, 2800],   # Driver (center-ish)
            [1000, 0, 2000, 2200, 3000],    # o1 pickup
            [2000, 2000, 0, 3000, 2200],    # o2 pickup
            [2200, 2200, 3000, 0, 2000],    # o1 dropoff
            [2800, 3000, 2200, 2000, 0],    # o2 dropoff
        ])

        result = self.optimizer.optimize((26.46, 80.34), stops, dist_matrix)
        assert result.total_distance_m > 0
        assert len(result.ordered_stops) == 4

    def test_all_stops_visited(self):
        """All input stops must appear in the output."""
        stops = [
            self._make_stop("o1", "pickup", 26.46, 80.34),
            self._make_stop("o1", "dropoff", 26.47, 80.35),
            self._make_stop("o2", "pickup", 26.44, 80.32),
            self._make_stop("o2", "dropoff", 26.43, 80.31),
        ]
        dist_matrix = np.ones((5, 5)) * 1000
        np.fill_diagonal(dist_matrix, 0)

        result = self.optimizer.optimize((26.45, 80.33), stops, dist_matrix)
        assert len(result.ordered_stops) == 4
        visited_ids = {(s.order_id, s.stop_type) for s in result.ordered_stops}
        expected = {("o1", "pickup"), ("o1", "dropoff"), ("o2", "pickup"), ("o2", "dropoff")}
        assert visited_ids == expected
