# Environmental Flood Detection & Geospatial Prediction System

## Introduction

This repository contains the Phase 1-4 foundation and interactive dashboard for a full-stack environmental flood system covering India. Environmental API access and status-driven visualization are available; flood predictions remain disabled until a verified model and validated training data are provided.

## Problem Statement

Flood assessment requires reproducible integration of meteorological, elevation, land-cover, radar, river-network, and historical disaster data. This project will provide a structured path from public datasets to geospatial analysis and machine-learning outputs.

## Objectives

1. Historical flood detection using satellite observations.
2. Future flood probability prediction using machine learning.
3. Geospatial flood susceptibility mapping.

## Phase 1 Features

- Flask REST API
- React/Vite dashboard
- Tailwind responsive layout
- React Router navigation
- Recharts-ready frontend
- React Leaflet base map
- Explicit planned dataset catalogue
- Honest pending-module status
- Environment-based CORS
- Vercel and Render configuration

No flood statistics, historical events, model accuracy, or prediction values are fabricated.

## Architecture

See [docs/architecture.md](docs/architecture.md).

## Technology Stack

- Frontend: React.js, Vite, Tailwind CSS, React Router, Recharts, React Leaflet
- Backend: Python, Flask, Flask-CORS
- Geospatial: GeoPandas, Rasterio, Shapely
- Machine learning: Scikit-learn
- Future database: PostgreSQL, PostGIS

## Directory Structure

```text
flood-detection-system/
  backend/
  frontend/
  data/
  models/
  notebooks/
  tests/
  docs/
```

## Local Setup

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

The backend runs at `http://localhost:5000`.

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The Vite frontend runs at `http://localhost:5173`.

Set `VITE_API_URL=http://localhost:5000` in the frontend environment file.

## API Documentation

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Application information |
| GET | `/api/health` | Backend health |
| GET | `/api/project-info` | Objectives, coverage, and stack |
| GET | `/api/datasets` | Planned catalogue; none is asserted downloaded |
| GET | `/api/system-status` | Module implementation status |

Phase 5 monitoring routes, operator access, alert semantics, provider provenance, scheduler limitations, and durable-storage requirements are documented in [docs/phase5_monitoring.md](docs/phase5_monitoring.md).

## Testing

From the project root:

```powershell
pytest -q tests
```

Frontend build:

```powershell
cd frontend
npm run build
```

## Dataset Sources

See [docs/dataset_sources.md](docs/dataset_sources.md).

## Phase 2 Data Collection

Phase 2 inventory and collection infrastructure is documented in [docs/phase2_data_collection_report.md](docs/phase2_data_collection_report.md).
The master inventory is stored in:

- `data/metadata/dataset_inventory.json`
- `data/metadata/dataset_inventory.csv`
- `data/metadata/india_coverage.json`

Collection scripts are located in `src/data_collection/`.

Examples:

```powershell
backend\.venv\Scripts\python.exe src\data_collection\download_manager.py rivers
backend\.venv\Scripts\python.exe src\data_collection\verify_downloads.py
```

Protected sources require official accounts and environment variables. Do not place credentials in source files.

For Copernicus downloads:

```text
COPERNICUS_ACCESS_TOKEN=<officially issued token>
```

For NASA Earthdata downloads, obtain an Earthdata account and set the official Earthdata credentials only in a local environment or secret manager.

## Phase 4 - Interactive Flood Dashboard

The dashboard adds actual-data overview cards, OpenStreetMap location selection, status-gated prediction forms, historical event filtering and tables, a map for source-attributed event records, and historical rainfall charts from the Open-Meteo archive API.

Backend routes:

- `GET /api/dashboard/overview`
- `GET /api/flood/historical`
- `GET /api/flood/locations`
- `GET /api/flood/model-status`
- `GET /api/environmental-data?latitude=<lat>&longitude=<lon>`
- `POST /api/flood/predict`

See [docs/phase4_dashboard.md](docs/phase4_dashboard.md) for event-file and verified model artifact contracts.

Current status: no verified Phase 3 model artifact, metadata, or validation report exists in the repository. No verified processed flood event file or training-observations CSV is present. Prediction endpoints return an unavailable status rather than producing a fallback prediction. Map and historical views show clear empty states until source-attributed records are installed in the documented processed-data schema.

## Phase 5 - Persistent Environmental Monitoring

The dashboard now supports a persistent SQLite monitoring registry, location selection on the India map, manually triggered Open-Meteo collection, current-estimate/forecast history, provider status, stale-data visibility, source-attributed advisory alerts, and alert acknowledgement. Monitoring markers are shown separately from historical flood events. Existing Open-Meteo request caching and the per-process request limit are reused.

The collector currently retrieves Open-Meteo current/forecast model estimates and modelled river-discharge forecasts only. It does not claim direct gauge measurements or live observations from IMD/NASA/Sentinel/SRTM/WorldCover/OSM. No values are imputed. Rainfall alerts are optional operator-configured estimate thresholds, unset by default, and are not official warnings.

The `MONITORING_ENABLE_SCHEDULER` setting defaults to false. SQLite is stored in the ignored `data/monitoring.sqlite3` by default; configure a durable Render disk or managed database before using it in production. Scheduler state uses a SQLite lease but is not a horizontally scaled job queue. Production write actions require the server-side `MONITORING_API_TOKEN`, entered by an operator for the current browser tab; it is never compiled into frontend code.

The Phase 3 model gate remains unchanged. `/api/monitoring/risk-assessment` and `/api/flood/risk-assessment` save an assessment only if the verified model and training-data requirements pass. No qualifying model or verified training dataset is present, so risk assessment remains unavailable.

See [docs/phase5_monitoring.md](docs/phase5_monitoring.md) for all monitoring routes, configuration, source-data labels, alert behavior, and deployment constraints.

Model artifact storage: keep `current_flood_model.joblib`, `future_flood_model.joblib`, their matching `*_model_metadata.json` files, and `data/processed/training_observations.csv` outside Git if file size or licensing requires it. Metadata must include an artifact SHA-256, feature schema, exact workflow label definition, verified label counts, model version, documented evaluation metrics, and spatial/temporal validation evidence. Configure the files through an approved durable deployment storage mechanism before deployment; Render ephemeral filesystem storage is not suitable for durable model files.

## Project Roadmap

- Phase 1: Foundation and requirements
- Phase 2: Verified public data acquisition and catalogue ingestion
- Phase 3: Preprocessing and label preparation
- Phase 4: Interactive dashboard and model-gated geospatial views (implemented; model/data-dependent functionality remains unavailable)
- Phase 5: Persistent environmental monitoring foundation (implemented; durable production storage and external providers remain unconfigured)
- Phase 6: Verified spatial/temporal model validation, operational prediction, and production database/deployment hardening

## Deployment

### Frontend - Vercel

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Set `VITE_API_URL` to the deployed backend URL.

### Backend - Render

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Set `FLASK_ENV=production`
- Set `CORS_ALLOWED_ORIGINS` to the deployed frontend origin

Deployment is prepared but not claimed complete until actual hosting and verification.

## Phase 3 - Environmental Data Integration

The backend provides real public-environment integration endpoints:

- `GET /api/environment/current`
- `GET /api/environment/forecast`
- `GET /api/environment/historical`
- `GET /api/environment/river-discharge`
- `GET /api/training-data/summary`
- `POST /api/training/prepare`
- `POST /api/training/current-flood`
- `POST /api/training/future-flood`
- `POST /api/prediction/current-flood`
- `POST /api/prediction/future-flood`

Open-Meteo endpoints are tested through the backend. A real `data/processed/training_observations.csv` file is required before training. No verified labels or trained models are claimed in the repository.

See [docs/phase3_environmental_data_integration.md](docs/phase3_environmental_data_integration.md),
[docs/current_flood_detection.md](docs/current_flood_detection.md),
[docs/future_flood_prediction.md](docs/future_flood_prediction.md), and
[docs/training_and_validation_report.md](docs/training_and_validation_report.md).

## GitHub Readiness

Run:

```powershell
git init
git add .
git commit -m "Initialize Phase 1 flood detection foundation"
git branch -M main
git remote add origin <repository-url>
git push -u origin main
```

Do not commit environment files, credentials, satellite data, processed data, or model artifacts.
