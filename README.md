# Environmental Flood Detection & Geospatial Prediction

India-wide dashboard for verified historical flood records, environmental monitoring, model-gated flood prediction, and geospatial review. The system does not fabricate flood observations, risk tiers, model metrics, or predictions. Prediction is disabled unless the backend validates a real model artifact, matching training data, and documented validation evidence.

## Seven dashboard modules

| Page | Route | Purpose |
|---|---|---|
| Dashboard | `/` | Actual monitoring status, historical-record counts, recent advisory alerts, model readiness, and links to the six other modules |
| Flood Risk Map | `/map` | Full-India view of validated model grid predictions, separate historical flood observations, and grey unknown areas |
| Flood Prediction | `/predict` | Coordinate selection, feature validation, environmental context, and inference through the verified backend model gate |
| Monitoring & Alerts | `/monitoring` | Monitoring locations, provider history, source freshness, and advisory-alert review/acknowledgement |
| Disaster Response | `/response` | General preparedness information, verified emergency contact links, and available validated local assessments |
| Analytics | `/analytics` | Historical-record trends, saved model-assessment summaries, monitoring time series, and validation status |
| Historical & Reports | `/historical` | Filtered historical event records, archived rainfall series, saved assessments, and CSV downloads |

These are the only application navigation items and page routes. Unknown paths redirect to `/`.

## Dynamic Flood Risk Map

The `/map` page loads Indian state and district boundaries dynamically from the public `geoBoundaries gbOpen` GeoJSON service and uses OpenStreetMap Nominatim for optional location search. State and district boundaries are returned in WGS84 (`EPSG:4326`). Current risk categories are High (75%-100%, red), Medium (50%-below 75%, orange), Low (25%-below 50%, yellow), and No Significant Risk (below 25%, green). Historical flood observations are a separate blue layer; unknown or insufficient-data areas are grey.

Current risk cells are produced by `GET /api/flood-risk/predictions`. The backend runs the actual `current_flood` model only when its registry validation succeeds and the configured environmental feature grid contains valid, source-attributed model inputs. The map does not synthesize grid cells or infer risk from rainfall alone. Missing models, missing environmental features, or invalid cells remain grey/unknown. The thresholds are provisional, are explicitly marked as requiring calibration, and are not for operational use until model calibration and threshold validation are complete.

Historical pixel markers use source pixel centers from the Global Flood Database (2000-2018), filtered to `flooded == 1` and `jrc_perm_water == 0`. The map shows an event-balanced subset of up to 6,000 actual pixels for performance; the generated CSV and GeoJSON retain all extracted pixels. The optional Earth Engine extraction is documented in [dataset_sources.md](docs/dataset_sources.md). No markers are shown when the generated, provenance-validated GeoJSON is absent. This layer is not a real-time observation or a current-risk prediction.

The project currently contains no validated model artifact, verified training observations, India-wide environmental feature grid, or generated historical pixel GeoJSON. Therefore the production map should show current prediction as unavailable and state boundaries as grey until those inputs are independently acquired, validated, and provisioned.

## Architecture

- **Frontend:** React, Vite, React Router, Tailwind CSS, React Leaflet, Recharts.
- **Backend:** Flask REST API, Flask-CORS, Joblib, pandas, scikit-learn.
- **Geospatial/data pipeline:** GeoPandas, Rasterio, Shapely, source-specific collection and validation utilities.
- **Monitoring persistence:** SQLite for local/single-instance use; use durable storage or a managed database for production persistence.
- **Maps:** OpenStreetMap base tiles. Blue historical markers are sampled centers of source-verified GFD flood pixels; current model assessments remain a separate layer.

The React application calls Flask using `VITE_API_URL`. The backend validates model artifacts and provenance before allowing prediction. Missing model/data requirements produce an unavailable response, not a substitute result.

## Data and model limitations

- The repository does not include verified processed flood-event records, training observations, or a validated Phase 3 model artifact.
- Therefore, flood prediction and high/moderate/low risk classifications may be unavailable. No risk category is derived from rainfall alone or from an empty dataset.
- Monitoring currently uses Open-Meteo current/forecast estimates and modelled river-discharge data. These are not direct gauge readings or official warnings.
- Historical rainfall from the Open-Meteo archive is reanalysis, not a direct ground-station observation.
- IMD, NASA GPM IMERG, SRTM, Sentinel-1, ESA WorldCover, and OSM source catalogues are not proof that data have been acquired or verified. See [docs/dataset_sources.md](docs/dataset_sources.md).
- Disaster Response is informational only. Follow local authorities and official emergency channels.

## Local development

### Backend

From the project root in PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

The Flask API runs at `http://localhost:5000`.

### Frontend

In a second PowerShell terminal:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

The Vite application runs at `http://localhost:5173`. Set `VITE_API_URL=http://localhost:5000` in `frontend/.env`.

## Environment variables

Set values in local `.env` files or the hosting provider’s environment settings. Never commit secrets.

| Variable | Where | Purpose |
|---|---|---|
| `VITE_API_URL` | Vercel/frontend | Backend base URL; do not include an API path |
| `FLASK_ENV` | Render/backend | Runtime configuration (`production` in deployment) |
| `CORS_ALLOWED_ORIGINS` | Render/backend | Comma-separated frontend origins, without paths or trailing slashes |
| `MONITORING_API_TOKEN` | Render/backend | Server-side authorization for monitoring write operations; never use a `VITE_` variable |
| `MONITORING_DATABASE_PATH` | Render/backend | Writable SQLite location; ephemeral storage is not durable |
| `MONITORING_ENABLE_SCHEDULER` | Render/backend | Optional background collection, disabled by default |
| `MONITORING_COLLECTION_INTERVAL_SECONDS` | Render/backend | Optional collection interval |
| `MONITORING_MAX_OBSERVATION_AGE_MINUTES` | Render/backend | Current-estimate freshness threshold |
| `MONITORING_HEAVY_RAINFALL_ALERT_MM_PER_HOUR` | Render/backend | Optional operator-configured advisory threshold |
| `MONITORING_PRECIPITATION_INCREASE_ALERT_MM` | Render/backend | Optional operator-configured advisory threshold |
| `EARTHDATA_USERNAME`, `EARTHDATA_PASSWORD` | Local acquisition environment | Optional protected NASA data acquisition credentials |
| `COPERNICUS_ACCESS_TOKEN` | Local acquisition environment | Optional protected Copernicus data acquisition token |
| `EARTHENGINE_PROJECT` | Local historical-pixel acquisition | Google Cloud project authorized for Earth Engine; use with a locally authenticated Earth Engine account |
| `HISTORICAL_FLOOD_GEOJSON_PATH` | Render/backend | Path to the generated historical flood pixel GeoJSON mounted or provisioned for the backend |
| `FLOOD_RISK_FEATURE_GRID_GEOJSON_PATH` | Render/backend | Path to a source-attributed EPSG:4326 feature grid used for gated current-model inference |

Monitoring write requests use `X-Monitoring-Token`; the operator enters the server-side token in the Monitoring & Alerts page, where it is stored for the current browser tab only.

## Application API

### Project and dashboard

- `GET /` — application information
- `GET /api/health` — backend health
- `GET /api/project-info` — project coverage, objectives, and technology
- `GET /api/datasets/summary` — inventory readiness summary (not proof of acquisition)
- `GET /api/dashboard/overview` — verified historical, training, and model status
- `GET /api/flood/historical` — verified event records; optional `start_date`, `end_date`, `state`, and `district`
- `GET /api/flood-risk/historical/coordinates` — validated GFD historical flood-pixel GeoJSON; returns `NO_DATA` with no markers when the generated dataset is absent
- `GET /api/flood-risk/predictions` — model-gated GeoJSON risk surface; missing model or feature grid returns an explicit unavailable status and no fabricated risks
- `GET /api/flood/model-status` — current and future model readiness
- `GET /api/environmental-data?latitude=<lat>&longitude=<lon>` — Open-Meteo current/forecast context
- `GET /api/environment/historical` — historical weather query with coordinates and date range

### Prediction

- `POST /api/prediction/current-flood`
- `POST /api/prediction/future-flood`

Both require the validated feature schema. They return a model-unavailable response when the artifact, verified labels, provenance, checksum, or validation evidence is missing.

### Full-India current-risk feature grid

The backend expects the externally acquired feature grid at `FLOOD_RISK_FEATURE_GRID_GEOJSON_PATH` (default: `data/processed/current_flood_feature_grid.geojson`). It must be a GeoJSON `FeatureCollection` in `EPSG:4326`, with collection metadata containing `data_source`, a timezone-aware ISO-8601 `data_timestamp` no more than 24 hours old, and a `feature_sources` mapping for every model feature. Each India-bounded polygon feature must have a stable `cell_id`, state/district identifiers, and the complete feature schema required by the trained pipeline. Features with missing/invalid inputs remain unknown. The API validates the schema and source metadata, then generates probabilities from the model; it does not fetch or fabricate the nationwide environmental grid itself. Keep generated data out of Git and provision it through durable, access-controlled storage.

### Monitoring & Alerts

- `GET /api/monitoring/locations`
- `POST /api/monitoring/locations`
- `DELETE /api/monitoring/locations/<id>`
- `POST /api/monitoring/locations/<id>/refresh`
- `POST /api/monitoring/refresh`
- `GET /api/monitoring/locations/<id>/history`
- `GET /api/monitoring/status`
- `GET /api/monitoring/sources`
- `GET /api/monitoring/alerts`
- `POST /api/monitoring/alerts/<id>/acknowledge`
- `GET /api/monitoring/risk-assessments`
- `POST /api/monitoring/risk-assessment`

Writes and acknowledgements require the configured operator token. Alerts are advisory, not official warnings.

## Tests and build

From the project root:

```powershell
pytest -q tests
cd frontend
npm ci
npm run build
```

## Deployment

### Vercel

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Set `VITE_API_URL` to the Render backend base URL, then redeploy.

### Render

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --bind 0.0.0.0:$PORT app:app`
- Set `FLASK_ENV`, `CORS_ALLOWED_ORIGINS`, `MONITORING_API_TOKEN`, and storage settings as appropriate.

Render's ordinary filesystem is ephemeral. Do not rely on it for durable monitoring history or model artifacts; use a persistent disk or managed database/storage strategy. Deployment is not claimed complete based on configuration alone.

## Project resources

- [Architecture and data flow](docs/architecture.md)
- [Requirements](docs/requirements.md)
- [Dataset sources and verification notes](docs/dataset_sources.md)
- [Dashboard and model contract](docs/phase4_dashboard.md)
- [Monitoring, alerts, and persistence](docs/phase5_monitoring.md)
- [Phase 2 collection report](docs/phase2_data_collection_report.md)
- [Phase 3 environmental integration](docs/phase3_environmental_data_integration.md)

The `src/data_collection/` scripts and backend preprocessing/training modules are retained because they support future verified data preparation and model integration. Large raw/processed datasets, local SQLite files, trained artifacts, credentials, caches, and build outputs remain excluded from Git.

## Model artifact destination

Verified Phase 3 model artifacts belong in `backend/models/`:

- `current_flood_model.joblib`
- `model_metadata.json`
- `feature_scaler.joblib`
- `feature_schema.json`

Training and model creation require a real `data/processed/training_observations.csv` containing flood/non-flood provenance, observation timestamps, coordinates, and validated environmental features. The project does not create placeholder models or substitute rule-based risk classifications.
