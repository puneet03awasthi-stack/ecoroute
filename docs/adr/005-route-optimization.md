# ADR-005: Nearest Neighbor + 2-opt for Route Optimization

**Status**: Accepted
**Date**: 2026-03-25

## Context

After clustering orders, each driver has a set of 5-15 orders (10-30 stops including pickups and dropoffs). We need to find the best visit order that minimizes total travel distance while respecting the constraint that each order's pickup must be visited before its dropoff.

This is a variant of the **Traveling Salesman Problem (TSP)** with precedence constraints.

## Decision

Use a two-phase approach:
1. **Nearest Neighbor** heuristic for route construction
2. **2-opt** local search for route improvement

## Rationale

### Phase 1: Nearest Neighbor (Construction)

The algorithm:
```
Start at driver's current location
Repeat until all stops visited:
    Find the nearest unvisited stop that satisfies precedence constraints
    Visit it
```

- **Time complexity**: O(n²) — for each of n stops, scan remaining stops
- **Solution quality**: Typically within 20-25% of optimal
- **Precedence handling**: Before visiting a dropoff, check that its corresponding pickup has already been visited. Skip if not.

### Phase 2: 2-opt (Improvement)

The algorithm:
```
Repeat until no improvement found:
    For each pair of edges (i, i+1) and (j, j+1):
        Reverse the sub-route between i+1 and j
        If total distance decreases AND precedence constraints still hold:
            Accept the reversal
```

Visual example:
```
Before:  A → B → C → D → E
Try:     A → D → C → B → E  (reversed B,C,D segment)
Keep if: shorter AND all pickups still before their dropoffs
```

- **Time complexity**: O(n²) per iteration, typically converges in O(n) iterations
- **Improvement**: Closes the gap to within ~5% of optimal

### Why Not Exact TSP Solver?

| Approach | Time Complexity | Quality | Practical for n=30? |
|---|---|---|---|
| Brute force | O(n!) | Optimal | No (30! = 2.6 × 10³²) |
| Branch & Bound | O(2^n) in worst case | Optimal | Borderline (2³⁰ = 10⁹) |
| NN + 2-opt | O(n³) | ~5% of optimal | Yes (27,000 operations) |

For cluster sizes of 10-30 stops:
- Exact solvers would take seconds to minutes per cluster
- NN + 2-opt takes milliseconds
- The 5% distance penalty is negligible compared to the complexity of implementing and explaining branch-and-bound

### Why Not Google OR-Tools?

OR-Tools is excellent but:
- It's a large dependency (hundreds of MB)
- It abstracts away the algorithm — harder to explain in interviews
- For our problem size, NN + 2-opt is sufficient
- Implementing it ourselves demonstrates understanding

### Precedence Constraints

Each order generates two stops: pickup (P) and dropoff (D). The constraint P → D must be maintained:
- During Nearest Neighbor: a dropoff is only eligible if its pickup has been visited
- During 2-opt: after each segment reversal, validate all P → D orderings; reject reversals that violate constraints

This is implemented via a `precedence` dictionary mapping `dropoff_index → pickup_index`.

### Distance Matrix

The optimizer takes a precomputed distance matrix as input:
- **OSRM available**: Real road distances via the Table API (`/table/v1/driving/`)
- **OSRM unavailable**: Haversine distance × 1.3 (road circuity factor)

The 1.3 factor is a well-known urban approximation. In Manhattan-grid cities it's closer to 1.4; in cities with radial roads it's closer to 1.2. We use 1.3 as a reasonable default.

## Implementation

```
File: backend/ml_engine/route_optimizer.py
Class: RouteOptimizer

Input:
  - driver_location: (lat, lng)
  - stops: List[Stop] with order_id, type (pickup/dropoff), lat, lng
  - distance_matrix: NxN numpy array (index 0 = driver, 1..N = stops)

Output:
  - OptimizedRoute with ordered stops, total distance, per-leg distances
```

## Consequences

### Positive
- Fast execution (milliseconds for typical cluster sizes)
- Correct handling of pickup-before-dropoff constraints
- Easy to understand, explain, and test
- No external dependencies beyond numpy

### Negative
- Not guaranteed optimal (but within ~5% for our problem sizes)
- 2-opt only considers segment reversals — 3-opt or Lin-Kernighan would find better solutions but add complexity
- No time-window constraints (all deliveries assumed flexible timing)
