# Phase 4 Dashboard and API

## What is available

- Dashboard cards are derived from local observation and historical-event files.
- OpenStreetMap provides an interactive basemap and a coordinate picker.
- Historical map markers and tables only read `data/processed/flood_events.csv`.
- Environmental time-series values are requested from the Open-Meteo archive API for the submitted coordinate and period.
- Current weather values are explicitly described as Open-Meteo model estimates, not direct station observations.
- Risk visualizations and predictions remain disabled until a validated artifact and its evidence are available.

## API routes

| Method | Route | Response source |
|---|---|---|
| GET | `/api/dashboard/overview` | Local training/event/inventory files and model readiness |
| GET | `/api/flood/historical` | `data/processed/flood_events.csv`; supports `start_date`, `end_date`, `state` |
| GET | `/api/flood/locations` | Source-attributed coordinates from the historical event file |
| GET | `/api/flood/model-status` | Model artifacts, training schema, provenance, checksum, and validation metadata |
| GET | `/api/environmental-data?latitude=&longitude=` | Open-Meteo forecast/current API |
| POST | `/api/flood/predict` | Verified current-flood model only |
| POST | `/api/prediction/current-flood` | Verified current-flood model only |
| POST | `/api/prediction/future-flood` | Verified next-24-hour model only |

Prediction request feature keys must match the Phase 3 model schema exactly: `latitude`, `longitude`, rainfall values and windows, forecast rainfall, elevation, slope, river distance, river discharge, and land-cover class. Empty or invalid values are rejected. There are no defaults for environmental values.

## Historical event file schema

`data/processed/flood_events.csv` must contain `latitude`, `longitude`, `event_date`, and `label_source`. Optional columns are `event_id`, `state`, and `observation_date`. Records without valid coordinates or mandatory provenance are excluded. This does not imply that missing records represent non-flood observations.

## Model enablement contract

For each workflow, provide a model artifact (`<workflow>_model.joblib`) and `<workflow>_model_metadata.json`. Metadata must include:

- `model_version`
- `sha256` matching the model artifact
- `feature_names` covering all required features
- `verified_binary_labels: true`
- the workflow-correct `label_definition`
- `validation_metrics`
- `spatial_temporal_validation` with documented `spatial_split` and `temporal_split` evidence
- verified positive and negative label counts

The training observations CSV must contain all model features, `observation_timestamp`, `flood_label`, `label_source`, and `label_observation_timestamp`. Both classes and non-empty provenance are required. The model is not loaded for prediction while any check fails.

Model artifact and processed data files are intentionally excluded from Git. Use a protected, durable deployment storage mechanism and provide checksummed metadata in the same deployment release. Do not rely on ephemeral Render local storage.

## Current observed project state

No processed training observations, verified historical flood event records, trained model artifacts, or model validation metadata are present. Therefore counts are zero, history and risk map overlays have empty states, and prediction endpoints return `MODEL_UNAVAILABLE`.
