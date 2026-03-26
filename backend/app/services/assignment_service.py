"""
Assignment Service — orchestrates the full optimization pipeline.

This is the core service that ties together:
1. Clustering (group orders by geography)
2. Route optimization (find best visit order per cluster)
3. ETA prediction (predict delivery time per leg)

It demonstrates clean separation: this service knows about the database
and API contracts, but the ML engine knows nothing about either.
"""

import sys
import os
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.driver import Driver
from app.models.assignment import Assignment, AssignmentOrder

# Add parent dir so ml_engine is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from ml_engine.clustering import DeliveryClusterer
from ml_engine.route_optimizer import RouteOptimizer, Stop
from ml_engine.eta_predictor import ETAPredictor, ETAFeatures
from ml_engine.distance_matrix import DistanceCalculator
from ml_engine.seed_data import generate_training_data


class OptimizationResult:
    def __init__(self):
        self.assignments = []
        self.clustering_metrics = None
        self.eta_metrics = None


class AssignmentService:
    def __init__(self, osrm_base_url: str | None = None):
        self.clusterer = DeliveryClusterer()
        self.optimizer = RouteOptimizer()
        self.eta_predictor = ETAPredictor()
        self.distance_calc = DistanceCalculator(osrm_base_url=osrm_base_url)

        # Train ETA model on synthetic data at startup
        self._train_eta_on_synthetic()

    def _train_eta_on_synthetic(self):
        """Bootstrap ETA model with synthetic training data."""
        features, actuals = generate_training_data(n_samples=500)
        self.eta_predictor.train(features, actuals, version="1.0.0-synthetic")

    def optimize(self, db: Session) -> OptimizationResult:
        """
        Run the full optimization pipeline.

        1. Fetch pending orders and active drivers
        2. Cluster orders by location
        3. Assign clusters to nearest drivers
        4. Optimize route within each cluster
        5. Predict ETA for each leg
        6. Persist assignments to database
        """
        result = OptimizationResult()

        # Fetch data
        pending_orders = db.query(Order).filter(Order.status == "pending").all()
        active_drivers = (
            db.query(Driver)
            .filter(Driver.is_active == True)
            .filter(Driver.current_lat.isnot(None))
            .all()
        )

        if not pending_orders:
            raise ValueError("No pending orders to optimize")
        if not active_drivers:
            raise ValueError("No active drivers with locations available")

        k = min(len(active_drivers), len(pending_orders))

        # Step 1: Cluster orders by midpoint of pickup/dropoff
        midpoints = []
        for order in pending_orders:
            mid_lat = (float(order.pickup_lat) + float(order.dropoff_lat)) / 2
            mid_lng = (float(order.pickup_lng) + float(order.dropoff_lng)) / 2
            midpoints.append((mid_lat, mid_lng))

        cluster_result = self.clusterer.cluster(midpoints, k)
        result.clustering_metrics = {
            "k": k,
            "silhouette_score": cluster_result.silhouette,
            "inertia": cluster_result.inertia,
        }

        # Group orders by cluster
        clusters: dict[int, list[Order]] = {}
        for i, label in enumerate(cluster_result.labels):
            clusters.setdefault(label, []).append(pending_orders[i])

        # Step 2: Assign each cluster to nearest available driver
        assigned_drivers = set()
        for cluster_id, orders in clusters.items():
            centroid = cluster_result.centroids[cluster_id] if cluster_id < len(cluster_result.centroids) else midpoints[0]

            # Find nearest unassigned driver
            best_driver = None
            best_dist = float("inf")
            for driver in active_drivers:
                if driver.id in assigned_drivers:
                    continue
                dist = self.distance_calc.get_distance(
                    float(driver.current_lat), float(driver.current_lng),
                    centroid[0], centroid[1],
                )
                if dist < best_dist:
                    best_dist = dist
                    best_driver = driver

            if not best_driver:
                continue

            assigned_drivers.add(best_driver.id)

            # Step 3: Build stops and optimize route
            stops = []
            for order in orders:
                stops.append(Stop(
                    order_id=str(order.id),
                    stop_type="pickup",
                    lat=float(order.pickup_lat),
                    lng=float(order.pickup_lng),
                    address=order.pickup_address,
                ))
                stops.append(Stop(
                    order_id=str(order.id),
                    stop_type="dropoff",
                    lat=float(order.dropoff_lat),
                    lng=float(order.dropoff_lng),
                    address=order.dropoff_address,
                ))

            # Build distance matrix: driver location + all stops
            all_points = [(float(best_driver.current_lat), float(best_driver.current_lng))]
            all_points.extend([(s.lat, s.lng) for s in stops])
            dist_matrix = self.distance_calc.get_matrix(all_points)

            route = self.optimizer.optimize(
                (float(best_driver.current_lat), float(best_driver.current_lng)),
                stops,
                dist_matrix,
            )

            # Step 4: Predict ETA for each leg
            waypoints = []
            cumulative_eta = 0.0
            for i, stop in enumerate(route.ordered_stops):
                leg_dist = route.leg_distances_m[i] if i < len(route.leg_distances_m) else 0
                eta_features = ETAFeatures(
                    distance_m=leg_dist,
                    hour_of_day=datetime.now().hour,
                    day_of_week=datetime.now().weekday(),
                    package_weight_kg=1.0,  # Could look up from order
                    vehicle_type=best_driver.vehicle_type,
                    num_stops_remaining=len(route.ordered_stops) - i - 1,
                )
                leg_eta = self.eta_predictor.predict(eta_features)
                cumulative_eta += leg_eta

                waypoints.append({
                    "order_id": stop.order_id,
                    "sequence": i + 1,
                    "type": stop.stop_type,
                    "lat": stop.lat,
                    "lng": stop.lng,
                    "address": stop.address,
                    "eta_minutes": round(cumulative_eta, 1),
                })

            # Step 5: Persist assignment
            assignment = Assignment(
                driver_id=best_driver.id,
                cluster_id=cluster_id,
                optimized_route={
                    "total_distance_m": route.total_distance_m,
                    "total_eta_minutes": round(cumulative_eta, 1),
                    "waypoints": waypoints,
                },
            )
            db.add(assignment)
            db.flush()  # Get assignment.id

            # Link orders to assignment
            for seq, order in enumerate(orders):
                order.status = "assigned"
                order.assigned_at = datetime.now(timezone.utc)
                link = AssignmentOrder(
                    assignment_id=assignment.id,
                    order_id=order.id,
                    sequence_number=seq + 1,
                )
                db.add(link)

            result.assignments.append({
                "driver_id": str(best_driver.id),
                "driver_name": best_driver.name,
                "cluster_id": cluster_id,
                "order_ids": [str(o.id) for o in orders],
                "route": {
                    "total_distance_m": route.total_distance_m,
                    "total_eta_minutes": round(cumulative_eta, 1),
                    "waypoints": waypoints,
                },
            })

        # ETA model metrics
        if self.eta_predictor.metrics:
            result.eta_metrics = {
                "version": self.eta_predictor.metrics.version,
                "mae": self.eta_predictor.metrics.mae,
                "r2": self.eta_predictor.metrics.r2,
                "n_samples": self.eta_predictor.metrics.n_samples,
            }

        db.commit()
        return result
