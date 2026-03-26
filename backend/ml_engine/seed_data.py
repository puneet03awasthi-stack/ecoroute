"""
Synthetic training data generator for ETA model.

Generates realistic delivery data based on:
- City coordinates (default: Kanpur, near HBTU)
- Time-of-day traffic patterns
- Vehicle type speed profiles
- Random noise for realism

This data bootstraps the ETA model before real deliveries accumulate.
"""

import random
import math
from ml_engine.eta_predictor import ETAFeatures
from ml_engine.distance_matrix import haversine


# Kanpur city center (near HBTU)
CITY_CENTER = (26.4499, 80.3319)
CITY_RADIUS_KM = 15

# Speed profiles (km/h) by vehicle type and time
SPEED_PROFILES = {
    "bike": {"base": 20, "rush_hour_factor": 0.85},
    "van": {"base": 30, "rush_hour_factor": 0.6},
    "truck": {"base": 25, "rush_hour_factor": 0.5},
}

RUSH_HOURS = {7, 8, 9, 17, 18, 19}  # Morning and evening rush


def generate_random_point(
    center: tuple[float, float] = CITY_CENTER,
    radius_km: float = CITY_RADIUS_KM,
) -> tuple[float, float]:
    """Generate a random point within radius_km of center."""
    # Random angle and distance
    angle = random.uniform(0, 2 * math.pi)
    dist = random.uniform(0, radius_km)

    # Convert km offset to lat/lng delta
    dlat = dist * math.cos(angle) / 111.0  # 1 degree lat = ~111 km
    dlng = dist * math.sin(angle) / (111.0 * math.cos(math.radians(center[0])))

    return (center[0] + dlat, center[1] + dlng)


def generate_training_data(
    n_samples: int = 500,
    seed: int = 42,
) -> tuple[list[ETAFeatures], list[float]]:
    """
    Generate synthetic ETA training data.

    For each sample:
    1. Generate random pickup and dropoff points
    2. Calculate road distance (haversine * 1.3)
    3. Compute realistic delivery time based on speed profile + noise
    4. Return features and actual delivery time

    Returns:
        (features_list, actual_minutes_list)
    """
    random.seed(seed)

    features_list = []
    actual_minutes = []

    for _ in range(n_samples):
        pickup = generate_random_point()
        dropoff = generate_random_point()

        # Distance
        straight_dist = haversine(pickup[0], pickup[1], dropoff[0], dropoff[1])
        road_dist = straight_dist * 1.3

        # Time context
        hour = random.randint(0, 23)
        day = random.randint(0, 6)
        weight = round(random.uniform(0.5, 30.0), 1)
        vehicle = random.choice(["bike", "van", "truck"])
        stops_remaining = random.randint(0, 10)

        # Calculate realistic ETA
        profile = SPEED_PROFILES[vehicle]
        speed_kmh = profile["base"]

        # Rush hour slowdown
        if hour in RUSH_HOURS:
            speed_kmh *= profile["rush_hour_factor"]

        # Weekend is slightly faster
        if day >= 5:
            speed_kmh *= 1.1

        # Heavier packages add loading time
        loading_minutes = weight * 0.1  # 6 seconds per kg

        # Base travel time
        travel_minutes = (road_dist / 1000.0) / speed_kmh * 60.0

        # Add noise (real-world variance: traffic lights, finding address, etc.)
        noise = random.gauss(0, travel_minutes * 0.15)

        actual = max(1.0, travel_minutes + loading_minutes + noise)

        features_list.append(ETAFeatures(
            distance_m=road_dist,
            hour_of_day=hour,
            day_of_week=day,
            package_weight_kg=weight,
            vehicle_type=vehicle,
            num_stops_remaining=stops_remaining,
        ))
        actual_minutes.append(round(actual, 1))

    return features_list, actual_minutes
