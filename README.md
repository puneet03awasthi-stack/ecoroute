# EcoRoute — Intelligent Delivery Optimizer

A full-stack logistics system that assigns delivery tasks to drivers, optimizes routes using AI/ML, and minimizes delivery time and distance.

**Problem Statement**: NAIROBI | **Team**: [Your Team Name] | **Duration**: 7 Days

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Setup Instructions](#setup-instructions)
- [API Documentation](#api-documentation)
- [AI/ML Components](#aiml-components)
- [Team Roles](#team-roles)
- [Key Design Decisions](#key-design-decisions)

---

## Project Overview

EcoRoute solves the real-world problem of last-mile delivery optimization. Given a set of delivery orders with pickup/dropoff locations and a fleet of drivers, the system:

1. **Clusters** orders geographically using K-Means (so each driver handles nearby deliveries)
2. **Optimizes routes** within each cluster using Nearest Neighbor + 2-opt heuristic
3. **Predicts ETAs** for each delivery leg using Ridge Regression
4. **Visualizes** everything on an interactive map with cluster colors, route polylines, and ML metrics

### Core Features

**Admin:**
- Create delivery orders with geolocation (pickup & dropoff)
- View all orders with status filtering and pagination
- Trigger route optimization (clusters + routes + ETAs in one pipeline)
- Monitor ML metrics (Silhouette Score, MAE, R-squared)

**Driver:**
- Select driver profile
- View assigned deliveries on an interactive map
- Follow optimized route with stop-by-stop checklist and ETAs
- Update delivery status (picked up / delivered)

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│              CLIENT LAYER (React + Leaflet)          │
│         Admin Dashboard  |  Driver Mobile View      │
└──────────────────┬──────────────┬───────────────────┘
                   │  REST/JSON   │
┌──────────────────▼──────────────▼───────────────────┐
│              API LAYER (FastAPI)                     │
│     /api/v1/orders | /api/v1/drivers | /api/v1/routes│
├─────────────────────────────────────────────────────┤
│              SERVICE LAYER                          │
│         OrderService | AssignmentService            │
└──────────────────────┬──────────────────────────────┘
          ┌────────────┼────────────┐
          ▼            ▼            ▼
  ┌──────────────┐ ┌────────┐ ┌──────────────┐
  │  ML ENGINE   │ │  DB    │ │  EXTERNAL    │
  │  (separate   │ │PostGIS │ │  OSRM        │
  │   package)   │ │        │ │  (fallback:  │
  │              │ │        │ │   Haversine)  │
  │ - Clustering │ │        │ └──────────────┘
  │ - Route Opt  │ │        │
  │ - ETA Pred   │ │        │
  └──────────────┘ └────────┘
```

**Key architectural decision**: The `ml_engine/` package is completely separate from the API layer. It takes plain Python data structures (lists, tuples, numpy arrays) and returns plain results. It has zero knowledge of FastAPI, SQLAlchemy, or HTTP. This enables:
- Independent unit testing (no HTTP or DB needed)
- Easy algorithm swapping (replace K-Means with DBSCAN without touching the API)
- Clean separation of optimization logic from business logic

See [ADR documents](docs/adr/) for detailed reasoning behind all architectural decisions.

---

## Tech Stack

| Layer | Technology | Rationale |
|---|---|---|
| **Backend** | Python 3.12 + FastAPI | Same language as ML code (no serialization boundary), auto-generates OpenAPI docs |
| **Database** | PostgreSQL 16 | Industry-standard relational DB with excellent geospatial support |
| **ML/AI** | scikit-learn + numpy + scipy | Lightweight, well-documented — demonstrates algorithm understanding over framework dependency |
| **Frontend** | React 18 + Vite | Fast dev server, modern build tooling |
| **Maps** | Leaflet.js + OpenStreetMap | Fully open-source, no API key required |
| **Routing** | OSRM (Open Source Routing Machine) | Free road-distance API with Haversine fallback |
| **ORM** | SQLAlchemy 2.0 | Type-safe, supports PostgreSQL-specific features |
| **Migrations** | Alembic | Versioned database schema management |
| **Containerization** | Docker + docker-compose | One-command setup for entire stack |

**Total cost: $0** — Every tool is open-source or genuinely free.

---

## Setup Instructions

### Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL 16 (or Docker)

### Option 1: Docker (Recommended)

```bash
git clone <repo-url>
cd ecoroute
docker-compose up --build
```

This starts:
- PostgreSQL on port `5432`
- Backend API on `http://localhost:8000` (docs at `/docs`)
- Frontend on `http://localhost:5173`

### Option 2: Manual Setup

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Create PostgreSQL database
createdb ecoroute

# Run migrations
alembic upgrade head

# Seed sample data
python ../scripts/seed_database.py

# Start server
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Verify Setup
- Backend health: `http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`
- Frontend: `http://localhost:5173`

---

## API Documentation

Full interactive docs available at `/docs` (Swagger UI) and `/redoc` when the backend is running.

### Orders

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/orders/` | Create new delivery order |
| `GET` | `/api/v1/orders/` | List orders (filter: `?status=pending&page=1&limit=20`) |
| `GET` | `/api/v1/orders/{id}` | Get order by ID |
| `PATCH` | `/api/v1/orders/{id}/status` | Update order status |
| `DELETE` | `/api/v1/orders/{id}` | Delete pending order |

### Drivers

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/drivers/` | Register new driver |
| `GET` | `/api/v1/drivers/` | List drivers (filter: `?active_only=true`) |
| `GET` | `/api/v1/drivers/{id}` | Get driver by ID |
| `PATCH` | `/api/v1/drivers/{id}/location` | Update driver GPS location |
| `PATCH` | `/api/v1/drivers/{id}/toggle-active` | Toggle active status |

### Routes & Optimization

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/routes/optimize` | Run full ML optimization pipeline |
| `GET` | `/api/v1/routes/assignments/{driver_id}` | Get active assignment for driver |
| `GET` | `/api/v1/routes/assignments` | List all assignments |

### Example: Optimization Response

```json
{
  "assignments": [
    {
      "driver_id": "uuid",
      "driver_name": "Rahul Sharma",
      "cluster_id": 0,
      "order_ids": ["uuid1", "uuid2"],
      "route": {
        "total_distance_m": 12450.5,
        "total_eta_minutes": 34.2,
        "waypoints": [
          {"order_id": "uuid1", "sequence": 1, "type": "pickup", "lat": 26.45, "lng": 80.33, "address": "HBTU Campus, Kanpur", "eta_minutes": 8.3}
        ]
      }
    }
  ],
  "ml_metadata": {
    "clustering": {"k": 3, "silhouette_score": 0.72, "inertia": 0.0045},
    "eta_model": {"version": "1.0.0-synthetic", "mae": 2.3, "r2": 0.87, "n_samples": 500}
  }
}
```

---

## AI/ML Components

### 1. Delivery Clustering (K-Means)

**Purpose**: Group geographically close orders so each driver handles a cluster of nearby deliveries.

**Implementation**: `backend/ml_engine/clustering.py`

- K = number of available drivers (dynamic)
- **Coordinate correction**: Raw lat/lng gives wrong Euclidean distances because longitude degrees shrink toward the poles. We scale longitude by `cos(mean_latitude)` before clustering.
- **Evaluation metric**: Silhouette Score (displayed on admin dashboard)

### 2. Route Optimization (Nearest Neighbor + 2-opt)

**Purpose**: Find the best visit order for stops within each cluster.

**Implementation**: `backend/ml_engine/route_optimizer.py`

- **Nearest Neighbor**: Greedy construction heuristic — visit the closest unvisited stop
- **2-opt improvement**: Iteratively reverse sub-segments to reduce total distance
- **Constraint**: Pickup must come before dropoff for each order
- Produces solutions within ~5% of optimal for typical cluster sizes

### 3. ETA Prediction (Ridge Regression)

**Purpose**: Predict delivery time in minutes for each route leg.

**Implementation**: `backend/ml_engine/eta_predictor.py`

**Features**: distance (km), hour of day, day of week, package weight, vehicle type (one-hot), stops remaining

**Why Ridge Regression**:
- Small data regime — regularization prevents overfitting
- Interpretable coefficients (e.g., "each km adds ~2.1 minutes")
- Fast retraining (milliseconds)
- **Evaluation metrics**: MAE (Mean Absolute Error), R-squared

### ML Pipeline Flow

```
Admin clicks "Optimize Routes"
  → Fetch pending orders + active drivers
  → K-Means clustering (group orders by geography)
  → Per cluster: build distance matrix (OSRM or Haversine)
  → Per cluster: Nearest Neighbor + 2-opt (optimize route)
  → Per leg: Ridge Regression (predict ETA)
  → Persist assignments to database
  → Return results with ML metrics
```

---

## Team Roles

| Member | Role | Responsibilities |
|---|---|---|
| Member 1 | Backend Lead | FastAPI setup, API endpoints, service layer, error handling |
| Member 2 | Database & Data | PostgreSQL schema, SQLAlchemy models, Alembic migrations, seed data |
| Member 3 | ML Engineer | Clustering, route optimization, ETA prediction, ML documentation |
| Member 4 | Frontend Lead | React app, Leaflet map, admin dashboard, driver view |
| Member 5 | Integration & DevOps | Docker setup, API client, testing, CI/CD, documentation |

---

## Key Design Decisions

All major decisions are documented as Architecture Decision Records (ADRs) in [`docs/adr/`](docs/adr/):

| ADR | Decision | Summary |
|---|---|---|
| [001](docs/adr/001-tech-stack.md) | Tech Stack | Python/FastAPI + PostgreSQL + React/Leaflet — single language for backend+ML |
| [002](docs/adr/002-geospatial-db.md) | PostGIS Geography | `GEOGRAPHY` type over `GEOMETRY` for correct geodesic distance calculations |
| [003](docs/adr/003-clustering-approach.md) | K-Means Correction | Scale longitude by cos(mean_lat) before clustering to fix Euclidean distortion |
| [004](docs/adr/004-eta-model-choice.md) | Ridge Regression | Chosen over neural networks for small-data stability and interpretability |
| [005](docs/adr/005-route-optimization.md) | NN + 2-opt | Heuristic TSP over exact solver — practical for cluster sizes of 5-15 orders |

---

## Project Structure

```
ecoroute/
├── backend/
│   ├── app/                    # FastAPI application
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── routers/            # API route handlers
│   │   └── services/           # Business logic layer
│   ├── ml_engine/              # ML components (separate package)
│   │   ├── clustering.py       # K-Means with coordinate correction
│   │   ├── route_optimizer.py  # Nearest Neighbor + 2-opt TSP
│   │   ├── eta_predictor.py    # Ridge Regression ETA model
│   │   └── distance_matrix.py  # Haversine + OSRM
│   ├── tests/                  # Unit and integration tests
│   └── alembic/                # Database migrations
├── frontend/
│   ├── src/
│   │   ├── pages/              # Admin Dashboard, Driver View
│   │   ├── components/         # Map, Orders, Drivers, ML Metrics
│   │   └── api/                # API client
├── docs/
│   └── adr/                    # Architecture Decision Records
├── scripts/                    # Seed data, utilities
└── docker-compose.yml          # One-command full stack setup
```

---

## License

This project was built as part of the HBTU Campus Drive evaluation for Ampcus Cyber.
