# Phase 2 Data Collection Report

## Collection Summary

No data file was downloaded or verified during this infrastructure phase. The inventory therefore contains **9 identified records**, **0 downloaded files**, **0 verified files**, **5 records requiring authentication**, **6 records requiring manual download**, and **0 failed downloads**.

These counts are calculated from the Phase 2 inventory and do not represent nationwide dataset completeness.

## India Coverage Reference

[data/metadata/india_coverage.json](../data/metadata/india_coverage.json) defines a provisional EPSG:4326 collection envelope. It is not an authoritative boundary dataset and must be replaced with a verified, appropriately licensed boundary before boundary-based collection.

## Dataset Records

### IMD Gridded Rainfall

- Official source: https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html
- Product: IMD gridded rainfall product
- Mechanism: Catalogue/manual navigation
- Status: `DOWNLOAD_PENDING`
- Verification: `NOT_VERIFIED`
- Geography: India
- Resolution: 0.25-degree and daily details require verification against acquired files
- Units: mm/day where applicable; requires verification
- Authentication: Not identified
- License and restrictions: Require verification
- Limitations: The source page is a catalogue, not a verified direct downloadable file.

### NASA GPM IMERG

- Official source: https://disc.gsfc.nasa.gov/datasets/GPM_3IMERGDF_07/summary
- Product: GPM IMERG Final Precipitation L3 1-day 0.1-degree
- Mechanism: NASA Earthdata authentication and documented Earthdata download tools
- Status: `ACCESS_REQUIRED`
- Verification: `NOT_VERIFIED`
- Geography: Global
- Resolution: 0.1 degree, daily
- Authentication: Earthdata account required
- License: NASA Earth science data terms require verification
- Limitations: Exact current product range and download granules require verification.

### SRTM 1 Arc-Second Global

- Official source: https://earthexplorer.usgs.gov/
- Product: SRTM 1 Arc-Second Global
- Mechanism: EarthExplorer account/search or supported USGS access
- Status: `ACCESS_REQUIRED`
- Verification: `NOT_VERIFIED`
- Resolution: 1 arc-second
- Temporal resolution: Static, acquisition year 2000
- Geography: India tile set requires selection
- Units: Elevation in meters
- Authentication: Account/access verification required
- Limitations: Exact India tile set and no-data values require verification after download.

### Sentinel-1 GRD

- Official source: https://dataspace.copernicus.eu/
- Documentation: https://documentation.dataspace.copernicus.eu/
- Product: Sentinel-1 Level-1 Ground Range Detected
- Mechanism: Copernicus Data Space Ecosystem API
- Status: `ACCESS_REQUIRED`
- Verification: `NOT_VERIFIED`
- Geography: Representative India flood-event scenes only
- Resolution: Product and scene dependent
- Authentication: Copernicus account and API token required
- Limitations: Acquisition dates, footprints, orbit, polarization, and processing level must be selected explicitly.

### ESA WorldCover

- Official source: https://esa-worldcover.org/en/data-access
- Product: ESA WorldCover 10 m land-cover tile or API product
- Mechanism: Official data-access tile/API selection
- Status: `DOWNLOAD_PENDING`
- Verification: `NOT_VERIFIED`
- Resolution: 10 m
- Temporal resolution: Release/reference year
- Geography: India tiles
- Authentication: No account identified in the inventory, but access procedure requires verification
- Limitations: Product release and exact tile URLs must be verified.

### Geofabrik India OSM Extract

- Official source: https://download.geofabrik.de/asia/india.html
- Direct product URL: https://download.geofabrik.de/asia/india-latest.osm.pbf
- Product: India `.osm.pbf` extract
- Mechanism: Public HTTP streaming with resume support
- Status: `DOWNLOAD_PENDING`
- Verification: `NOT_VERIFIED`
- Geography: India
- CRS: EPSG:4326
- License: ODbL; attribution required
- Authentication: No
- Limitations: Large file, snapshot date must be captured, and waterways are not complete official hydrography.

### MODIS Global Flood Database

- Official source: https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1
- Mechanism: Earth Engine or documented export
- Status: `ACCESS_REQUIRED`
- Verification: `NOT_VERIFIED`
- Temporal coverage: 2000-2018 in the catalog record
- Authentication: Earth Engine access
- Limitations: Limited temporal coverage and not a complete India flood record.

### Copernicus EMS Flood Extents

- Official source: https://emergency.copernicus.eu/
- Mechanism: Activation-specific manual access
- Status: `DOWNLOAD_PENDING`
- Verification: `NOT_VERIFIED`
- Authentication: Activation/export procedure requires verification
- Limitations: No activation or extent is assumed until an activation is identified and downloaded.

### NRSC NDEM

- Official source: https://ndem.nrsc.gov.in/
- Mechanism: Official portal navigation
- Status: `ACCESS_REQUIRED`
- Verification: `NOT_VERIFIED`
- Geography: India
- Authentication: Portal access procedure requires verification
- Limitations: Downloadable product names and public licenses require verification.

## Download Scripts

- `src/data_collection/download_rainfall.py`
- `src/data_collection/download_dem.py`
- `src/data_collection/download_sentinel1.py`
- `src/data_collection/download_landcover.py`
- `src/data_collection/download_rivers.py`
- `src/data_collection/download_flood_events.py`
- `src/data_collection/download_manager.py`
- `src/data_collection/verify_downloads.py`

The scripts support HTTPS streaming, retry, timeouts, resume where the server supports ranges, duplicate prevention, and SHA-256 calculation. Missing or unverified URLs are rejected rather than invented.

## Authentication

Do not commit credentials. Configure only local environment variables or a deployment secret manager:

- `EARTHDATA_USERNAME`
- `EARTHDATA_PASSWORD`
- `COPERNICUS_ACCESS_TOKEN`
- `CORS_ALLOWED_ORIGINS`

## Manual Download Instructions

1. Use the official source URL in the inventory.
2. Sign in only through the official source's account process.
3. Select the exact product and relevant India tiles or scenes.
4. Save the downloaded file in the matching `data/raw/<category>/` directory.
5. Run `verify_downloads.py`.
6. Review the generated CSV and JSON inventory records.

## Testing and Remaining Limitations

The download and API test suite passed 13 tests. Live external access was not used to claim acquisition of any dataset. Remaining work is source-specific authentication, exact tile selection, and manual product verification.
