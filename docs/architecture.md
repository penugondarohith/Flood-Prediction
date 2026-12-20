# System Architecture

## Phase 1 Architecture

```text
React/Vite frontend
  -> reusable fetch API service
  -> environment-configured VITE_API_URL
  -> Flask REST API
  -> route blueprints
  -> JSON responses
```

The backend is separated into application initialization, configuration, routes, services, utilities, and tests. Phase 1 services are intentionally not implementing download, preprocessing, or machine-learning behavior.

## Verified dataset and model data flow

```text
Official public sources
  -> controlled acquisition
  -> data/raw
  -> GeoPandas/Rasterio/Shapely preprocessing
  -> data/processed and data/labels
  -> Scikit-learn training
  -> models
  -> Flask geospatial and prediction APIs
  -> React/Leaflet/Recharts
```

The future database will use PostgreSQL and PostGIS, but no database connection is enabled in Phase 1.

## Phase 5 monitoring data flow

```text
React Monitoring page
  -> Flask monitoring routes (production writes require server-side operator token)
  -> existing Open-Meteo client (cache, retry, request limit)
  -> SQLite monitoring store
  -> source-attributed observations, forecasts, retrieval logs, and advisory alerts
  -> history/status APIs
  -> React environmental trends, combined monitoring alerts, and distinct map markers
```

The local SQLite database is ignored by Git and stores provider timestamps, retrieval timestamps, units, source IDs, data-kind, and quality notes. Current provider estimates and forecasts are not direct station observations. The optional scheduler is disabled by default and uses a SQLite lease; production use requires durable single-instance storage. Horizontal scale requires a shared database and dedicated scheduler. Flood-risk records are written only after the existing verified-model readiness gate; the current repository has no qualifying model and therefore emits no assessments.

## Deployment Topology

- Frontend: Vercel from the `frontend` root directory.
- Backend: Render from the `backend` root directory.
- CORS: configured through `CORS_ALLOWED_ORIGINS`.
- Monitoring writes: configured through `MONITORING_API_TOKEN`; never exposed as a frontend build variable.
- Monitoring storage: configure durable storage explicitly for Render; default local SQLite is ephemeral in ordinary hosted deployments.
