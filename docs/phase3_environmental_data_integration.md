# Phase 3 Environmental Data Integration

## Public API Integration

The backend contains Open-Meteo forecast, archive, and flood-discharge clients. Requests are validated for WGS84 coordinates and use retries and timeouts.

## Working API Verification

API connectivity must be verified by an explicit request with real coordinates and dates. No fixed observations are stored in code.

## Pending Integrations

- IMD official API/product access
- NASA GPM Earthdata-granule acquisition
- USGS SRTM tile acquisition and slope extraction
- ESA WorldCover tile acquisition
- OSM waterway extraction
- Verified historical flood labels
- Sentinel-1 acquisition and interpretation

## Training Data

The common schema is documented in the training dataset builder. Training data is read only from `data/processed/training_observations.csv`. Unknown labels are excluded.

No synthetic observations or labels are generated.
