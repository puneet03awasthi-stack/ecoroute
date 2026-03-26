# ADR-002: PostgreSQL with Geospatial Data Modeling

**Status**: Accepted
**Date**: 2026-03-25

## Context

Our system stores delivery locations (pickup/dropoff coordinates) and needs to compute distances, find nearby points, and perform spatial queries efficiently. We need to decide how to store and query geospatial data.

## Decision

Use **PostgreSQL** with latitude/longitude stored as `NUMERIC(9,6)` columns, with the Haversine formula implemented in the application layer for distance calculations.

For future scalability, the schema is designed to be easily upgraded to PostGIS `GEOGRAPHY` columns with spatial indexes.

## Rationale

### Why PostgreSQL over MongoDB

- **Relational integrity**: Our data model has clear relationships (Orders belong to Assignments, Assignments belong to Drivers). Foreign keys and JOIN operations are natural fits.
- **JSONB support**: PostgreSQL's `JSONB` type gives us document-store flexibility where needed (e.g., `optimized_route` field) while maintaining relational structure everywhere else.
- **Mature ecosystem**: Alembic migrations, SQLAlchemy ORM, excellent tooling.

### Why NUMERIC(9,6) for coordinates

- Stores latitude (-90 to 90) and longitude (-180 to 180) with 6 decimal places
- 6 decimal places gives ~0.11 meter precision — more than sufficient for street addresses
- Simple, portable, no extensions required
- Distance calculations use the Haversine formula in Python (in `ml_engine/distance_matrix.py`)

### Why Haversine in application code

The Haversine formula calculates great-circle distance on a sphere:

```
a = sin²(Δlat/2) + cos(lat1) × cos(lat2) × sin²(Δlng/2)
distance = 2R × arcsin(√a)
```

This is computed in Python rather than SQL because:
1. The ML engine needs distance matrices (NxN) for clustering and route optimization — batch computation in numpy is faster than N² SQL queries
2. OSRM provides real road distances when available — the application layer handles the fallback logic

### Spatial Index Equivalent

We create standard B-tree indexes on `status` and use application-level filtering. For a production system with millions of orders, we would upgrade to PostGIS `GEOGRAPHY` columns with GiST spatial indexes.

## Schema Design Highlights

1. **Generated-style logic**: `straight_line_distance` is computed by the application at order creation time, serving as an ML feature without repeated calculation.

2. **Timestamp tracking**: `created_at`, `assigned_at`, `picked_up_at`, `delivered_at` enable ETA model training — the difference between timestamps gives ground-truth delivery times.

3. **JSONB for routes**: `assignments.optimized_route` stores the variable-length waypoint list as JSON. This avoids over-normalization while remaining queryable.

## Consequences

### Positive
- No extension dependencies — works with any standard PostgreSQL installation
- Simple to understand and debug
- Haversine in Python integrates naturally with ML pipeline
- Schema is upgrade-ready for PostGIS if needed

### Negative
- No spatial indexing for "find all orders within 5km" queries (acceptable at our scale)
- Distance calculations happen in application code rather than SQL
