# Environmental Flood Detection & Geospatial Prediction System

## Introduction

This repository is the Phase 1 foundation for a full-stack environmental flood system covering India. It establishes the architecture and interfaces for future satellite-based flood detection, flood probability prediction, and geospatial risk mapping without claiming datasets or predictions exist.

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

## Project Roadmap

- Phase 1: Foundation and requirements
- Phase 2: Verified public data acquisition and catalogue ingestion
- Phase 3: Preprocessing and label preparation
- Phase 4: Geospatial susceptibility mapping
- Phase 5: Scikit-learn model training and prediction
- Phase 6: Production database integration and deployment hardening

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
