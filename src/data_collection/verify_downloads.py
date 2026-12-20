import csv
import hashlib
import json
from pathlib import Path

import pandas as pd
import rasterio
import geopandas as gpd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INVENTORY_JSON = PROJECT_ROOT / "data" / "metadata" / "dataset_inventory.json"
INVENTORY_CSV = PROJECT_ROOT / "data" / "metadata" / "dataset_inventory.csv"
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_file(path):
    result = {"exists": path.exists(), "file_size_bytes": 0, "sha256": "", "readable": False}
    if not path.exists() or path.stat().st_size == 0:
        return result
    result["file_size_bytes"] = path.stat().st_size
    result["sha256"] = sha256(path)
    suffix = path.suffix.lower()
    try:
        if suffix in {".tif", ".tiff"}:
            with rasterio.open(path) as raster:
                result.update({
                    "readable": True,
                    "crs": raster.crs.to_string() if raster.crs else "",
                    "width": raster.width,
                    "height": raster.height,
                    "bounds": list(raster.bounds),
                    "nodata": raster.nodata,
                    "spatial_coverage": "raster bounds available",
                })
                if raster.width <= 0 or raster.height <= 0:
                    result["readable"] = False
        elif suffix in {".csv"}:
            pd.read_csv(path, nrows=1)
            result["readable"] = True
        elif suffix in {".gpkg", ".geojson", ".shp"}:
            frame = gpd.read_file(path, rows=1)
            result["readable"] = True
            result["crs"] = str(frame.crs) if frame.crs else ""
            result["spatial_coverage"] = "vector geometry bounds available" if not frame.empty else "no features read"
        elif suffix in {".zip"}:
            result["readable"] = True
        elif suffix in {".pbf"}:
            result["readable"] = False
            result["verification_error"] = "PBF format validation requires an OSM PBF reader"
        else:
            result["readable"] = True
    except Exception as error:
        result["readable"] = False
        result["verification_error"] = str(error)
    return result


def load_inventory():
    if not INVENTORY_JSON.exists():
        return []
    return json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))


def save_inventory(records):
    INVENTORY_JSON.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    if not records:
        return
    fieldnames = list(records[0].keys())
    with INVENTORY_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def main():
    records = load_inventory()
    for record in records:
        filename = record.get("filename")
        if not filename:
            continue
        relative = {
            "Rainfall": "rainfall",
            "Elevation": "elevation",
            "Satellite Imagery": "sentinel1",
            "Land Cover": "landcover",
            "River Network": "rivers",
            "Historical Flood Data": "flood_events",
        }.get(record["category"], "")
        path = RAW_DIR / relative / filename
        inspection = inspect_file(path)
        record["file_size_bytes"] = inspection["file_size_bytes"] or None
        record["sha256"] = inspection["sha256"]
        if inspection["exists"] and inspection["file_size_bytes"] > 0:
            record["download_status"] = "DOWNLOADED"
            record["download_date"] = record.get("download_date") or "Requires access log update"
            if inspection["readable"]:
                record["verification_status"] = "VERIFIED"
                record["download_status"] = "VERIFIED"
                record["crs"] = inspection.get("crs") or record.get("crs", "")
                record["notes"] = (record.get("notes", "") + " " + json.dumps(inspection, sort_keys=True)).strip()
            else:
                record["verification_status"] = "FAILED"
                record["download_status"] = "FAILED"
                record["notes"] = (record.get("notes", "") + " " + str(inspection.get("verification_error", "Unreadable file"))).strip()
    save_inventory(records)
    print(json.dumps({"inventory": str(INVENTORY_JSON), "records": len(records)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
