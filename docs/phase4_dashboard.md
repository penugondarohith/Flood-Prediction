# Seven-page Dashboard and Model/API Contract

## Navigation

The frontend exposes exactly these routes:

| Page | Route |
|---|---|
| Dashboard | `/` |
| Flood Risk Map | `/map` |
| Flood Prediction | `/predict` |
| Monitoring & Alerts | `/monitoring` |
| Disaster Response | `/response` |
| Analytics | `/analytics` |
| Historical & Reports | `/historical` |

Historical and monitoring points remain distinct from model risk classes. Risk colors are used only for records with an explicit supported tier from a validated model assessment. No boundary layer or risk surface is invented when verified data are absent.

## Frontend API use

| Method | Route | Page use |
|---|---|---|
| GET | `/api/health` | Backend health verification |
| GET | `/api/project-info` | Project information API |
| GET | `/api/datasets/summary` | Analytics readiness summary |
| GET | `/api/dashboard/overview` | Dashboard summary and model readiness |
| GET | `/api/flood/historical` | Map, analytics, historical records; supports date, state, and district filters |
| GET | `/api/flood/model-status` | Prediction and analytics model gating |
| GET | `/api/environmental-data?latitude=&longitude=` | Prediction environmental context |
| GET | `/api/environment/historical` | Historical rainfall report |
| POST | `/api/prediction/current-flood` | Validated current-flood inference only |
| POST | `/api/prediction/future-flood` | Validated next-24-hour inference only |
| GET/POST/DELETE | `/api/monitoring/locations` | Monitoring registry |
| GET | `/api/monitoring/locations/<id>/history` | Monitoring and analytics trends |
| GET | `/api/monitoring/status` | Dashboard and monitoring status |
| GET | `/api/monitoring/sources` | Monitoring source status |
| GET | `/api/monitoring/alerts` | Dashboard and Monitoring & Alerts |
| POST | `/api/monitoring/alerts/<id>/acknowledge` | Alert acknowledgement |
| GET | `/api/monitoring/risk-assessments` | Map, response, analytics, and historical reports |
| POST | `/api/monitoring/risk-assessment` | Optional model-gated stored assessment |

Monitoring writes and acknowledgements require `X-Monitoring-Token`. The frontend stores an operator-entered token in the current tab's session storage; it is not embedded in the build.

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

## Historical event schema

`data/processed/flood_events.csv` must contain `latitude`, `longitude`, `event_date`, and `label_source`. Optional columns are `event_id`, `state`, `district`, and `observation_date`. Records without valid coordinates or mandatory provenance are excluded. This does not imply that missing records represent non-flood observations.

## Current repository limitations

No processed training observations, verified historical flood event records, trained model artifacts, or model validation metadata are present. Therefore map and history views show empty states, prediction remains unavailable, and Analytics reports missing evidence rather than fabricated values. Monitoring estimates are labelled by source and data kind; they are not direct gauge observations or official warnings.
