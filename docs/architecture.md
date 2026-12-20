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

## Future Data Flow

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

## Deployment Topology

- Frontend: Vercel from the `frontend` root directory.
- Backend: Render from the `backend` root directory.
- CORS: configured through `CORS_ALLOWED_ORIGINS`.
