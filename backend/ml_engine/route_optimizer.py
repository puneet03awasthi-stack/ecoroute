"""
Route Optimization using Nearest Neighbor + 2-opt improvement.

Solves a variant of the Traveling Salesman Problem (TSP):
    - Start at driver's current location
    - Visit all pickup points, then corresponding dropoff points
    - Constraint: pickup must come before dropoff for each order

DESIGN DECISION (ADR-005):
    Why Nearest Neighbor + 2-opt instead of exact solver?

    With typical cluster sizes of 5-15 orders (10-30 stops):
    - Nearest Neighbor alone gives solutions within 20-25% of optimal
    - 2-opt local search closes most of that gap (within ~5% of optimal)
    - Exact branch-and-bound is O(n!) — unnecessary for this scale
    - The combination is O(n^2) per 2-opt iteration, converges quickly

    For production at scale, we'd consider Google OR-Tools or Concorde.
    For this use case, NN+2-opt is the pragmatic choice.
"""

import numpy as np
from dataclasses import dataclass


@dataclass
class Stop:
    order_id: str
    stop_type: str  # "pickup" or "dropoff"
    lat: float
    lng: float
    address: str


@dataclass
class OptimizedRoute:
    ordered_stops: list[Stop]  # Stops in optimized visit order
    total_distance_m: float
    leg_distances_m: list[float]  # Distance for each leg


class RouteOptimizer:
    """
    Optimizes delivery routes using construction heuristic + local search.

    Usage:
        optimizer = RouteOptimizer()
        route = optimizer.optimize(driver_location, stops, distance_matrix)
    """

    def optimize(
        self,
        driver_location: tuple[float, float],
        stops: list[Stop],
        distance_matrix: np.ndarray,
    ) -> OptimizedRoute:
        """
        Find near-optimal visit order for stops.

        Args:
            driver_location: (lat, lng) of driver's starting position
            stops: List of Stop objects (pickups and dropoffs)
            distance_matrix: (N+1) x (N+1) matrix where index 0 = driver location,
                            indices 1..N = stops in order of the stops list

        Returns:
            OptimizedRoute with ordered stops and distances.
        """
        n = len(stops)
        if n == 0:
            return OptimizedRoute(ordered_stops=[], total_distance_m=0, leg_distances_m=[])

        if n == 1:
            return OptimizedRoute(
                ordered_stops=stops,
                total_distance_m=distance_matrix[0][1],
                leg_distances_m=[distance_matrix[0][1]],
            )

        # Build pickup-before-dropoff constraints
        # Map order_id -> (pickup_index, dropoff_index) in stops list
        precedence = self._build_precedence(stops)

        # Step 1: Nearest Neighbor construction
        order = self._nearest_neighbor(distance_matrix, n, precedence)

        # Step 2: 2-opt improvement
        order = self._two_opt(distance_matrix, order, precedence)

        # Build result
        ordered_stops = [stops[i] for i in order]
        leg_distances = []
        prev = 0  # driver location is index 0
        for idx in order:
            leg_distances.append(float(distance_matrix[prev][idx + 1]))
            prev = idx + 1

        total = sum(leg_distances)

        return OptimizedRoute(
            ordered_stops=ordered_stops,
            total_distance_m=round(total, 2),
            leg_distances_m=[round(d, 2) for d in leg_distances],
        )

    def _build_precedence(self, stops: list[Stop]) -> dict[int, int]:
        """
        Build precedence constraints: pickup must come before dropoff.

        Returns:
            Dict mapping dropoff_index -> pickup_index (dropoff must come after pickup)
        """
        pickups = {}  # order_id -> stop index
        precedence = {}  # dropoff_idx -> pickup_idx

        for i, stop in enumerate(stops):
            if stop.stop_type == "pickup":
                pickups[stop.order_id] = i
            elif stop.stop_type == "dropoff" and stop.order_id in pickups:
                precedence[i] = pickups[stop.order_id]

        return precedence

    def _nearest_neighbor(
        self,
        dist_matrix: np.ndarray,
        n: int,
        precedence: dict[int, int],
    ) -> list[int]:
        """
        Greedy nearest-neighbor construction heuristic.

        Starting from the driver (index 0 in distance matrix),
        repeatedly visit the nearest unvisited stop that satisfies
        pickup-before-dropoff constraints.
        """
        visited = set()
        order = []
        current = 0  # Start at driver location (index 0 in matrix)

        for _ in range(n):
            best_next = None
            best_dist = float("inf")

            for j in range(n):
                if j in visited:
                    continue

                # Check precedence: if j is a dropoff, its pickup must already be visited
                if j in precedence and precedence[j] not in visited:
                    continue

                dist = dist_matrix[current][j + 1]  # +1 because driver is index 0
                if dist < best_dist:
                    best_dist = dist
                    best_next = j

            if best_next is not None:
                visited.add(best_next)
                order.append(best_next)
                current = best_next + 1

        return order

    def _two_opt(
        self,
        dist_matrix: np.ndarray,
        order: list[int],
        precedence: dict[int, int],
        max_iterations: int = 100,
    ) -> list[int]:
        """
        2-opt local search improvement.

        Iteratively reverses sub-segments of the route.
        Accepts a reversal only if it reduces total distance
        AND maintains pickup-before-dropoff constraints.

        How 2-opt works:
            For route [A, B, C, D, E], try reversing every sub-segment:
            - Reverse [B, C] -> [A, C, B, D, E]
            - Reverse [B, C, D] -> [A, D, C, B, E]
            - etc.
            Keep the reversal if total distance improves.
        """
        best = list(order)
        improved = True
        iterations = 0

        while improved and iterations < max_iterations:
            improved = False
            iterations += 1

            for i in range(len(best) - 1):
                for j in range(i + 1, len(best)):
                    new_order = best[:i] + list(reversed(best[i : j + 1])) + best[j + 1 :]

                    if not self._respects_precedence(new_order, precedence):
                        continue

                    old_dist = self._route_distance(dist_matrix, best)
                    new_dist = self._route_distance(dist_matrix, new_order)

                    if new_dist < old_dist:
                        best = new_order
                        improved = True

        return best

    def _respects_precedence(self, order: list[int], precedence: dict[int, int]) -> bool:
        """Check that all pickups come before their corresponding dropoffs."""
        position = {stop_idx: pos for pos, stop_idx in enumerate(order)}
        for dropoff_idx, pickup_idx in precedence.items():
            if position.get(dropoff_idx, 0) < position.get(pickup_idx, 0):
                return False
        return True

    def _route_distance(self, dist_matrix: np.ndarray, order: list[int]) -> float:
        """Calculate total distance for a given visit order."""
        total = dist_matrix[0][order[0] + 1]  # Driver to first stop
        for i in range(len(order) - 1):
            total += dist_matrix[order[i] + 1][order[i + 1] + 1]
        return total
