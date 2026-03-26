# ADR-003: K-Means Clustering with Coordinate Correction

**Status**: Accepted
**Date**: 2026-03-25

## Context

We need to group pending delivery orders into clusters so that each driver handles geographically close deliveries. The number of clusters equals the number of available drivers.

## Decision

Use **K-Means clustering** with a **longitude scaling correction** applied before clustering.

## Rationale

### Why K-Means

- Required by the problem statement's acceptable approaches
- Well-suited for partitioning data into K groups of roughly equal geographic spread
- K is known in advance (= number of available drivers)
- Fast: O(n × k × iterations) — handles hundreds of orders in milliseconds

### The Coordinate Correction Problem

**K-Means minimizes Euclidean distance.** But Euclidean distance on raw latitude/longitude is geometrically incorrect:

- 1 degree of **latitude** = ~111 km (constant everywhere)
- 1 degree of **longitude** = ~111 × cos(latitude) km (shrinks toward poles)

At Kanpur (latitude ~26.4°):
- 1° latitude = 111 km
- 1° longitude = 111 × cos(26.4°) = 111 × 0.896 = **99.4 km**

Without correction, K-Means treats 1° of longitude the same as 1° of latitude, creating clusters that are ~12% stretched in the east-west direction.

### Our Correction

Before clustering, we transform coordinates:

```python
corrected_lng = lng × cos(mean_latitude)
```

This converts to approximate Cartesian coordinates where 1 unit in both axes represents the same physical distance. The approximation is valid for city-scale areas (error < 0.1% within a 50km radius).

### Alternative Considered: DBSCAN

DBSCAN (Density-Based Spatial Clustering) doesn't require specifying K in advance and can use the Haversine metric directly. However:
- We **know** K (= number of drivers)
- DBSCAN may produce uneven cluster sizes (some drivers get many orders, others get few)
- DBSCAN classifies sparse orders as "noise" (unassigned) — we want every order assigned

### Evaluation Metric: Silhouette Score

We compute and display the **Silhouette Score** after each clustering run:
- Range: [-1, 1]
- Interpretation: Higher means orders are well-matched to their cluster and poorly-matched to neighboring clusters
- Typical good value: > 0.5

The score is returned in the API response and displayed on the admin dashboard, proving the clustering is meaningful.

## Implementation

```
File: backend/ml_engine/clustering.py
Class: DeliveryClusterer

Input:  List of (lat, lng) midpoints for pending orders
        K = number of active drivers
Output: Cluster labels, centroids, silhouette score, inertia
```

## Consequences

### Positive
- Correct geographic clustering (not distorted by coordinate system)
- Deterministic results (random_state=42) for reproducibility
- Quality metric (silhouette score) proves the clustering is meaningful
- Every order gets assigned (no "noise" points)

### Negative
- Assumes roughly spherical Earth (fine for city-scale)
- K-Means prefers convex, similarly-sized clusters — elongated delivery corridors may split unnaturally
- The correction is an approximation (exact would use projected coordinates like UTM)
