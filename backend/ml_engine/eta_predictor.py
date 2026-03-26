"""
ETA Prediction using Ridge Regression.

Predicts delivery time in minutes for each route leg.

DESIGN DECISION (ADR-004):
    Why Ridge Regression over Neural Networks or Random Forest?

    1. Small data regime: With synthetic + few days of real data,
       high-variance models (neural nets) will overfit.
    2. Ridge's L2 regularization prevents overfitting on correlated
       features (distance metrics are inherently correlated).
    3. Interpretable coefficients: We can explain that "each additional
       km adds ~2.1 minutes" — important for the evaluation interview.
    4. Fast training: Retrains in milliseconds, enabling on-demand retraining.

    If we had months of real data, we'd consider Gradient Boosted Trees.
"""

import os
import numpy as np
import joblib
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from dataclasses import dataclass


@dataclass
class ETAModelMetrics:
    mae: float  # Mean Absolute Error in minutes
    r2: float  # R-squared (1.0 = perfect, 0.0 = predicts mean)
    n_samples: int
    version: str


@dataclass
class ETAFeatures:
    """Feature vector for one delivery leg."""
    distance_m: float  # Road distance in meters
    hour_of_day: int  # 0-23
    day_of_week: int  # 0=Monday, 6=Sunday
    package_weight_kg: float
    vehicle_type: str  # "bike", "van", "truck"
    num_stops_remaining: int


class ETAPredictor:
    """
    Predicts delivery ETA using Ridge Regression.

    Features:
        1. distance_m: Primary predictor — longer distance = more time
        2. hour_of_day: Captures traffic patterns (rush hour = slower)
        3. day_of_week: Weekend vs weekday patterns
        4. package_weight_kg: Heavier packages = longer loading/unloading
        5. vehicle_type (one-hot): Bikes are slower but navigate traffic better
        6. num_stops_remaining: Fatigue factor

    Usage:
        predictor = ETAPredictor()
        predictor.train(training_data)
        eta = predictor.predict(features)
    """

    VEHICLE_TYPES = ["bike", "van", "truck"]

    def __init__(self, alpha: float = 1.0):
        """
        Args:
            alpha: Ridge regularization strength.
                   Higher = more regularization = simpler model.
                   1.0 is sklearn's default; good for our feature count.
        """
        self.model = Ridge(alpha=alpha)
        self.is_trained = False
        self.version = "0.0.0"
        self.metrics: ETAModelMetrics | None = None

    def _featurize(self, features: ETAFeatures) -> np.ndarray:
        """Convert ETAFeatures to numeric vector for the model."""
        vehicle_one_hot = [1.0 if features.vehicle_type == vt else 0.0 for vt in self.VEHICLE_TYPES]

        return np.array([
            features.distance_m / 1000.0,  # Convert to km for better coefficient scale
            features.hour_of_day / 24.0,  # Normalize to [0, 1]
            features.day_of_week / 6.0,  # Normalize to [0, 1]
            features.package_weight_kg,
            features.num_stops_remaining,
            *vehicle_one_hot,
        ])

    def _featurize_batch(self, features_list: list[ETAFeatures]) -> np.ndarray:
        """Convert list of features to matrix."""
        return np.array([self._featurize(f) for f in features_list])

    def train(
        self,
        features_list: list[ETAFeatures],
        actual_minutes: list[float],
        version: str = "1.0.0",
    ) -> ETAModelMetrics:
        """
        Train the ETA model.

        Args:
            features_list: Training features
            actual_minutes: Ground truth delivery times in minutes
            version: Model version string

        Returns:
            ETAModelMetrics with evaluation metrics.
        """
        X = self._featurize_batch(features_list)
        y = np.array(actual_minutes)

        # Split for evaluation (80/20)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        self.model.fit(X_train, y_train)
        self.is_trained = True
        self.version = version

        # Evaluate on test set
        y_pred = self.model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)

        self.metrics = ETAModelMetrics(
            mae=round(mae, 2),
            r2=round(r2, 4),
            n_samples=len(features_list),
            version=version,
        )

        return self.metrics

    def predict(self, features: ETAFeatures) -> float:
        """Predict ETA in minutes for a single delivery leg."""
        if not self.is_trained:
            # Fallback: simple distance-based estimate
            # Average urban speed ~25 km/h
            return (features.distance_m / 1000.0) / 25.0 * 60.0

        X = self._featurize(features).reshape(1, -1)
        prediction = self.model.predict(X)[0]
        return max(1.0, round(prediction, 1))  # Minimum 1 minute

    def predict_batch(self, features_list: list[ETAFeatures]) -> list[float]:
        """Predict ETAs for multiple legs."""
        return [self.predict(f) for f in features_list]

    def save(self, path: str) -> None:
        """Save trained model to disk."""
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
        joblib.dump({"model": self.model, "version": self.version}, path)

    def load(self, path: str) -> None:
        """Load trained model from disk."""
        data = joblib.load(path)
        self.model = data["model"]
        self.version = data["version"]
        self.is_trained = True
