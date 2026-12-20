# Public Dataset Sources

All catalogue entries are planned and no download or availability claim is made until files are obtained and verified.

| Dataset | Official source | Spatial resolution | Temporal resolution | Units | Licensing | Coverage | Availability |
|---|---|---|---|---|---|---|---|
| IMD rainfall | https://mausam.imd.gov.in/ | Requires verification | Requires verification | Rainfall units require verification | Requires verification | India | Official source; download process/details require verification |
| NASA GPM IMERG | https://gpm.nasa.gov/data/imerg | Requires verification | Requires verification | Requires verification | NASA Earth science data terms require verification | Global, including India | Public; exact access and file format require verification |
| SRTM DEM | https://www.earthdata.nasa.gov/data/instruments/srtm | Requires verification | Static | Elevation units require verification | Requires verification | Near-global, including India | Public; exact distribution product require verification |
| Sentinel-1 SAR | https://dataspace.copernicus.eu/ | Requires verification | Requires verification | SAR backscatter units require verification | Copernicus data terms require verification | Global, including India | Public access to individual scenes; acquisition method requires verification |
| ESA WorldCover | https://esa-worldcover.org/ | 10 m is commonly published, but project use requires verification | Static published release | Land-cover class | ESA WorldCover terms require verification | Global, including India | Public source; exact release URL require verification |
| OpenStreetMap river networks | https://www.openstreetmap.org/ | Vector feature detail varies | Varies with contributions | Coordinates and feature attributes | ODbL; attribution required | Global, including India | Public; extraction and compliant redistribution require verification |
| NRSC historical disaster information | https://www.nrsc.gov.in/ | Requires verification | Requires verification | Requires verification | Requires verification | India | Official source; historical catalog and machine-retrievable datasets require verification |
| Global Flood Database v1 (primary historical extent source) | https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1 | Earth Engine catalog narrative states 250 m; band table states 30 m. Extraction records the live `flooded` band projection scale. | 913 mapped events, 2000-02-17 through 2018-12-10; `duration` is days and uses 3-day composites | `flooded` and `jrc_perm_water` are binary; `duration` and `clear_views` are days; `clear_perc` is percent | CC BY-NC 4.0; attribution and non-commercial restriction apply | Global collection, clipped to India state boundaries for this project | Public Earth Engine collection; an authorized Earth Engine project and authentication are required to extract pixels |
| India Flood Inventory-Impacts (event reference) | https://zenodo.org/records/16994648 | Event/district records; coordinate availability varies by row | Historical event inventory, 1967-2023 | Event duration in days; impact fields and units follow the published CSV | CC BY-NC 4.0 | India | Open Zenodo record; reference/validation only, not a source of flood-pixel coordinates |

## Extracting historical flood pixels

The project acquisition script reads the Global Flood Database collection
`GLOBAL_FLOOD_DB/MODIS_EVENTS/V1`, clips mapped events to the project's
geoBoundaries India state geometries, and samples source pixel centers where
`flooded == 1` and `jrc_perm_water == 0`. It retains event ID/date, per-pixel
duration, clear-view count, clear percentage, native pixel scale, source and
license. It does not convert an event or district centroid into a flood pixel.

The official catalog's spatial-resolution documentation is internally
inconsistent: the overview describes a 250 m product, while its band table
states 30 m. The pipeline uses each `flooded` band's native Earth Engine
projection and records its nominal scale in the generated metadata and rows;
verify this against the live collection before scientific interpretation.

Earth Engine access is not available in every environment. Install the backend
and optional extraction dependencies, authenticate with an Earth Engine
account, and run from the project root:

```powershell
python -m pip install -r backend/requirements.txt -r src/data_collection/requirements-gfd.txt
earthengine authenticate
$env:EARTHENGINE_PROJECT = "<authorized Google Cloud project ID>"
python src/data_collection/extract_gfd_flood_pixels.py
```

Successful extraction creates the following local, generated files:

- `data/processed/historical_flood_coordinates.geojson`
- `data/processed/historical_flood_coordinates.csv`
- `data/processed/historical_flood_coordinates_metadata.json`

The CSV/GeoJSON are ignored by Git because pixel-level exports can be large.
The map API shows no historical pixel markers until a valid GeoJSON is present
at `HISTORICAL_FLOOD_GEOJSON_PATH`. Mount or provision that data file in the
backend deployment; do not commit credentials or assume Render's ephemeral
filesystem preserves it.

The Zenodo India Flood Inventory is licensed CC BY-NC 4.0 and may be used as an
event-reference catalogue. Its event records are not substituted for
satellite-derived flood-pixel coordinates. For the Global Flood Database cite:
Tellman et al. (2021), https://doi.org/10.1038/s41586-021-03695-w, and the
Cloud to Street / Dartmouth Flood Observatory collection. Confirm that planned
deployment and use comply with the non-commercial terms of both datasets.

## Verification Requirement

Before Phase 2 ingestion, document exact product identifiers, retrieval URLs, license terms, file schemas, projections, temporal coverage, spatial coverage, units, and checksums for each downloaded dataset.
