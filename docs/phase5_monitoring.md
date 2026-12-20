# Phase 5 - Persistent Environmental Monitoring

## Delivered capabilities

- SQLite-backed location registry, environmental history, source/retrieval status, operator alerts, and risk-assessment records.
- Location creation, soft removal, reactivation at a prior coordinate, and retained history for removed locations.
- Manual collection from the existing Open-Meteo current/forecast API and river-discharge API.
- Optional process-local background collection, disabled by default.
- Data freshness and provider availability status, filtered history endpoints, advisory alerts within the Monitoring & Alerts page, and trend visualization.
- Map markers for monitored locations are visually separate from historical flood-event markers.
- A model-risk endpoint that delegates to the existing verified Phase 3 model gate; it cannot produce rule-based or fallback predictions.

## Environmental-data provenance

| Stored data | Source | Data kind and caveat |
|---|---|---|
| Current precipitation, humidity, temperature, wind | Open-Meteo Forecast API | `current_model_estimate`; not a direct ground-station measurement |
| Hourly precipitation, rain, soil moisture | Open-Meteo Forecast API | `forecast`; provider forecast estimate |
| Calendar-day rain/precipitation totals | Open-Meteo Forecast API | `forecast_calendar_day`; not a rolling 24-hour total |
| Daily river discharge | Open-Meteo Flood API | `modelled_discharge_forecast`; not a local river gauge observation |

Every stored record includes source ID, value, units, provider observation time, retrieval time, data kind, and quality/provenance text. API failures are logged and surfaced; missing measurements are not filled with defaults. IMD, NASA GPM, Sentinel-1, SRTM, WorldCover, and OSM are not acquired by this monitoring collector. Their inventory status remains unchanged until acquisition and verification.

## API

Write endpoints accept `X-Monitoring-Token: <MONITORING_API_TOKEN>` when a token is configured. Production write operations are disabled with HTTP 503 until the server-side token is configured. In local development, writes are enabled with no token unless one is configured. Never put the server token in a `VITE_*` variable.

| Method | Endpoint | Purpose |
|---|---|---|
| GET / POST | `/api/monitoring/locations` | List or add monitoring locations |
| DELETE | `/api/monitoring/locations/<id>` | Soft-remove location; retain history |
| POST | `/api/monitoring/locations/<id>/refresh` | Fetch and persist available environmental data |
| POST | `/api/monitoring/refresh` | Refresh all active locations; HTTP 207 for partial failure |
| GET | `/api/monitoring/locations/<id>/history` | Filter persisted measurements with `start`, `end`, `variable`, `data_kind`, and `limit` |
| GET | `/api/monitoring/data` | Latest persisted records; optional `location_id` and `limit` |
| GET | `/api/monitoring/status` | Active/stale locations, scheduler state, and source availability |
| GET | `/api/monitoring/sources` | Source catalogue and last retrieval details |
| GET | `/api/monitoring/alerts` | Filter alerts by status, state, severity, and limit |
| POST | `/api/monitoring/alerts/<id>/acknowledge` | Acknowledge an advisory alert |
| GET | `/api/monitoring/risk-assessments` | Previously model-gated assessment records |
| POST | `/api/monitoring/risk-assessment` | Persist an assessment only if the verified current-flood model gate passes |
| POST | `/api/flood/risk-assessment` | Compatible alias of the model-gated assessment endpoint |

Coordinates must fit the documented approximate India bounding box (latitude 6-38, longitude 68-98); this rectangular check is not an administrative-boundary polygon test. Duplicate points are identified after rounding to six decimal places.

Risk-assessment requests require `location_id` and the complete Phase 3 feature schema. Submitted coordinates must match the selected monitoring location. The existing model readiness checks require a verified artifact, metadata/checksum, correct feature schema, verified binary labels, and documented spatial/temporal validation metrics. If any condition is missing, the endpoint responds `MODEL_UNAVAILABLE` with the missing requirements and creates no risk record. Current repository state has no verified model or training labels, so prediction remains unavailable. The duplicate `/api/flood/risk-assessment` alias has been removed; use `/api/monitoring/risk-assessment`.

## Alerts

Provider failures, absent measurements, and stale current estimates can be recorded. Optional configuration can trigger rainfall-estimate alerts:

- `MONITORING_HEAVY_RAINFALL_ALERT_MM_PER_HOUR`: forecast precipitation trigger in mm/hour.
- `MONITORING_PRECIPITATION_INCREASE_ALERT_MM`: change between provider current-precipitation intervals in mm.

Both settings are unset by default. Such alerts are operator-configured signals based on provider estimates; they are not flood predictions, official warnings, or emergency-service notifications. No email, SMS, or public alert delivery is implemented.

## Persistence, scheduler, and deployment

The default SQLite file is `data/monitoring.sqlite3` and is ignored by Git. Set `MONITORING_DATABASE_PATH` to an appropriate writable path. SQLite is suitable for local development and a single backend instance with durable storage. Render's ordinary filesystem is ephemeral: configure a persistent disk before enabling production monitoring, or migrate to a managed PostgreSQL/PostGIS backend before horizontal scaling. The previously observed Render configuration used `/tmp/monitoring.sqlite3`; data at that path is ephemeral and may be lost on restart or redeploy.

Set `MONITORING_ENABLE_SCHEDULER=true` to start the opt-in background collector; it remains disabled by default. `MONITORING_COLLECTION_INTERVAL_SECONDS` has a 60-second minimum and defaults to 900 seconds. A SQLite lease avoids concurrent scheduled runs across workers sharing the same file, but SQLite cannot coordinate independent instances without shared durable storage. The existing Open-Meteo client also enforces a 60-outbound-request-per-minute per-process limit; request volume grows with the monitored-location count. For production scale, use a dedicated scheduler/queue and shared database rather than enabling a thread in multiple autoscaled instances.

Other settings:

| Setting | Default | Description |
|---|---|---|
| `MONITORING_MAX_OBSERVATION_AGE_MINUTES` | `120` | Freshness threshold for current model estimates |
| `MONITORING_API_TOKEN` | empty | Server-side token for monitoring write operations |
| `MONITORING_DATABASE_PATH` | `data/monitoring.sqlite3` | SQLite storage path |
| `MONITORING_ENABLE_SCHEDULER` | `false` | Enable background collection |

## Local operation

From `backend`, copy `.env.example` to `.env`, configure a local path if desired, then start the Flask service. From `frontend`, set `VITE_API_URL` and start Vite. Add a monitoring location, save the operator token in the current browser tab if configured, and use **Refresh now** to retrieve and persist provider records. No automatic collection occurs while the scheduler setting remains false.
