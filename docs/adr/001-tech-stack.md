# ADR-001: Tech Stack Selection

**Status**: Accepted
**Date**: 2026-03-25

## Context

We need to choose a tech stack for a full-stack logistics system with AI/ML components, built by a 5-person team in 7 days. The stack must support geospatial data, ML model training/inference, interactive maps, and REST APIs.

## Decision

| Layer | Choice |
|---|---|
| Backend | Python 3.12 + FastAPI |
| Database | PostgreSQL 16 |
| ML | scikit-learn + numpy + scipy |
| Frontend | React 18 + Vite |
| Maps | Leaflet.js + OpenStreetMap |
| ORM | SQLAlchemy 2.0 |
| Containerization | Docker + docker-compose |

## Rationale

### Python + FastAPI over Node.js/Express or Django

- **Single language for backend + ML**: The ML engine (clustering, regression, optimization) is written in Python. Using Python for the API means the service layer can `import ml_engine` directly — no inter-process communication, no serialization overhead, no separate ML microservice.
- **FastAPI auto-generates OpenAPI docs**: Visiting `/docs` gives interactive Swagger UI for free. This satisfies the API documentation requirement with zero extra effort.
- **Async support**: FastAPI supports `async/await` natively if we need non-blocking I/O (e.g., calling OSRM).
- **Why not Django**: Django's ORM doesn't support PostGIS as cleanly as SQLAlchemy + GeoAlchemy2. Django REST Framework adds boilerplate we don't need for a 7-day project.

### scikit-learn over TensorFlow/PyTorch

- Our ML tasks (K-Means, Ridge Regression) are classical ML, not deep learning.
- scikit-learn is purpose-built for these algorithms, with well-tested implementations.
- Using TensorFlow for K-Means would signal misunderstanding of the problem.

### Leaflet over Google Maps

- Leaflet is open-source with no API key, no billing account, no usage limits.
- Google Maps requires a billing account (even for free tier) and adds vendor lock-in.
- This eliminates the risk of "using APIs without explanation" — we control the entire map stack.

## Consequences

### Positive
- Entire team can work in two languages (Python + JavaScript) instead of three
- ML code is directly importable, no service boundaries
- Zero-cost stack — no API keys, no cloud services required
- Auto-generated API documentation

### Negative
- Python is slower than Go/Rust for pure computation (acceptable for our scale)
- Team members need familiarity with both Python and React
