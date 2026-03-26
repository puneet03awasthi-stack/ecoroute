"""Tests for ETA prediction model."""

import os
import tempfile
import pytest
from ml_engine.eta_predictor import ETAPredictor, ETAFeatures
from ml_engine.seed_data import generate_training_data


class TestETAPredictor:
    """Test Ridge Regression ETA model."""

    def setup_method(self):
        self.predictor = ETAPredictor(alpha=1.0)

    def test_untrained_fallback(self):
        """Untrained model should use distance-based fallback."""
        features = ETAFeatures(
            distance_m=5000,  # 5 km
            hour_of_day=12,
            day_of_week=2,
            package_weight_kg=2.0,
            vehicle_type="van",
            num_stops_remaining=3,
        )
        eta = self.predictor.predict(features)
        # 5km at 25 km/h = 12 minutes
        assert 10 < eta < 15

    def test_train_on_synthetic_data(self):
        """Model should train successfully on synthetic data."""
        features, actuals = generate_training_data(n_samples=200, seed=42)
        metrics = self.predictor.train(features, actuals, version="test-1.0")

        assert metrics.mae > 0
        assert metrics.r2 > 0  # Should explain some variance
        assert metrics.n_samples == 200
        assert metrics.version == "test-1.0"

    def test_trained_model_predicts_reasonable_eta(self):
        """Trained model should give reasonable ETA predictions."""
        features, actuals = generate_training_data(n_samples=500, seed=42)
        self.predictor.train(features, actuals)

        # Predict for a 5km trip in a van at noon
        eta = self.predictor.predict(ETAFeatures(
            distance_m=5000,
            hour_of_day=12,
            day_of_week=2,
            package_weight_kg=2.0,
            vehicle_type="van",
            num_stops_remaining=3,
        ))
        # 5km in a van should be roughly 5-20 minutes
        assert 1 < eta < 30

    def test_longer_distance_higher_eta(self):
        """Longer distances should predict higher ETAs."""
        features, actuals = generate_training_data(n_samples=500, seed=42)
        self.predictor.train(features, actuals)

        short = self.predictor.predict(ETAFeatures(
            distance_m=2000, hour_of_day=12, day_of_week=2,
            package_weight_kg=1.0, vehicle_type="van", num_stops_remaining=3,
        ))
        long = self.predictor.predict(ETAFeatures(
            distance_m=15000, hour_of_day=12, day_of_week=2,
            package_weight_kg=1.0, vehicle_type="van", num_stops_remaining=3,
        ))
        assert long > short

    def test_minimum_eta_is_one_minute(self):
        """Predictions should never be less than 1 minute."""
        features, actuals = generate_training_data(n_samples=200, seed=42)
        self.predictor.train(features, actuals)

        eta = self.predictor.predict(ETAFeatures(
            distance_m=10,  # Very short distance
            hour_of_day=12,
            day_of_week=2,
            package_weight_kg=0.5,
            vehicle_type="bike",
            num_stops_remaining=0,
        ))
        assert eta >= 1.0

    def test_batch_predict(self):
        """Batch prediction should return one ETA per input."""
        features, actuals = generate_training_data(n_samples=200, seed=42)
        self.predictor.train(features, actuals)

        batch = [
            ETAFeatures(distance_m=3000, hour_of_day=8, day_of_week=1,
                        package_weight_kg=1.0, vehicle_type="van", num_stops_remaining=2),
            ETAFeatures(distance_m=7000, hour_of_day=18, day_of_week=4,
                        package_weight_kg=5.0, vehicle_type="truck", num_stops_remaining=5),
        ]
        results = self.predictor.predict_batch(batch)
        assert len(results) == 2
        assert all(r >= 1.0 for r in results)

    def test_save_and_load(self):
        """Model should persist and reload correctly."""
        features, actuals = generate_training_data(n_samples=200, seed=42)
        self.predictor.train(features, actuals, version="save-test")

        test_input = ETAFeatures(
            distance_m=5000, hour_of_day=12, day_of_week=2,
            package_weight_kg=2.0, vehicle_type="van", num_stops_remaining=3,
        )
        original_prediction = self.predictor.predict(test_input)

        # Save and load
        with tempfile.NamedTemporaryFile(suffix=".joblib", delete=False) as f:
            path = f.name

        try:
            self.predictor.save(path)

            loaded = ETAPredictor()
            loaded.load(path)
            loaded_prediction = loaded.predict(test_input)

            assert abs(original_prediction - loaded_prediction) < 0.01
            assert loaded.version == "save-test"
        finally:
            os.unlink(path)

    def test_r2_score_on_synthetic_data(self):
        """R-squared on synthetic data should be reasonably high."""
        features, actuals = generate_training_data(n_samples=500, seed=42)
        metrics = self.predictor.train(features, actuals)
        # Synthetic data has clear patterns, R2 should be decent
        assert metrics.r2 > 0.5
