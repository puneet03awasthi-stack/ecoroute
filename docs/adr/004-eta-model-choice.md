# ADR-004: Ridge Regression for ETA Prediction

**Status**: Accepted
**Date**: 2026-03-25

## Context

We need to predict the estimated time of arrival (ETA) for each delivery leg. This prediction is displayed to both admins and drivers, and its accuracy directly impacts route planning and customer communication.

## Decision

Use **Ridge Regression** (L2-regularized linear regression) trained on synthetic data, with the ability to retrain on real delivery data as it accumulates.

## Rationale

### Why Ridge Regression

| Factor | Ridge Regression | Random Forest | Neural Network |
|---|---|---|---|
| **Training data needed** | ~100 samples | ~1000+ samples | ~10,000+ samples |
| **Overfitting risk** | Low (L2 regularization) | Medium (can memorize) | High (many parameters) |
| **Training speed** | Milliseconds | Seconds | Minutes |
| **Interpretability** | High (coefficients) | Low (feature importance only) | None (black box) |
| **Prediction speed** | Microseconds | Milliseconds | Milliseconds |

**Our situation**: We start with ~500 synthetic training samples. In production, we'd accumulate real data over days/weeks. Ridge Regression is the correct choice for this data regime because:

1. **Small data + regularization**: L2 penalty prevents overfitting when features outnumber meaningful patterns. With 8 features and 500 samples, this matters.

2. **Correlated features**: Distance in meters and distance in km are perfectly correlated. Road distance and straight-line distance are highly correlated. L2 regularization handles multicollinearity gracefully (unlike L1/Lasso, which arbitrarily drops one).

3. **Interpretable coefficients**: We can explain predictions:
   - "Each additional km adds ~2.1 minutes"
   - "Rush hour adds ~35% to travel time"
   - This matters for the evaluation interview.

### Feature Engineering

| Feature | Rationale |
|---|---|
| `distance_m / 1000` | Primary predictor — scaled to km for readable coefficients |
| `hour_of_day / 24` | Captures traffic patterns (normalized to [0,1]) |
| `day_of_week / 6` | Weekend vs weekday (normalized) |
| `package_weight_kg` | Heavier packages = longer loading/unloading time |
| `num_stops_remaining` | Fatigue and queue factor |
| `vehicle_type` (one-hot) | Bikes, vans, trucks have different speed profiles |

### Training Data Strategy

**Phase 1 (Day 1-7)**: Train on synthetic data generated from:
- Random Kanpur locations with realistic distances
- Speed profiles by vehicle type (bike: 20 km/h, van: 30 km/h, truck: 25 km/h)
- Rush hour slowdowns (7-9 AM, 5-7 PM)
- Gaussian noise (±15%) for realism

**Phase 2 (Production)**: As real deliveries complete, the actual delivery time is computed from `picked_up_at` and `delivered_at` timestamps. The model can be retrained via the `/ml/eta/train` endpoint.

### Evaluation Metrics

We track and display two metrics:

- **MAE (Mean Absolute Error)**: Average prediction error in minutes. Target: < 5 minutes.
- **R-squared**: Proportion of variance explained. Range [0, 1]. Target: > 0.7.

Both are returned in the optimization API response and shown on the admin dashboard.

### Why Not a Simple Formula?

A naive approach: `ETA = distance / average_speed`. This ignores:
- Time-of-day effects (rush hour can double travel time)
- Vehicle type differences
- Loading time (correlates with package weight)
- Route complexity (more remaining stops = more overhead)

Ridge Regression captures all these factors with minimal complexity.

## Implementation

```
File: backend/ml_engine/eta_predictor.py
Class: ETAPredictor

Methods:
  train(features, actuals, version) → ETAModelMetrics
  predict(features) → float (minutes)
  save(path) / load(path) — persist model to disk via joblib

Fallback: If model is not trained, uses distance/25kmh * 60 as estimate
```

## Consequences

### Positive
- Stable, interpretable predictions from day one (synthetic data)
- Fast training enables on-demand retraining
- Quality metrics prove the model adds value
- Coefficients can be inspected and explained in interviews

### Negative
- Linear model can't capture non-linear relationships (e.g., traffic congestion spikes)
- Synthetic training data may not perfectly match real-world patterns
- Model improves slowly — needs weeks of real data to reach peak accuracy
