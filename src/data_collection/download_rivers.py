import argparse
from pathlib import Path

from download_utils import download_file


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--url",
        default="https://download.geofabrik.de/asia/india-latest.osm.pbf",
    )
    parser.add_argument("--output", default="data/raw/rivers")
    args = parser.parse_args()
    print(download_file(args.url, Path(args.output) / "india-latest.osm.pbf"))
    return 0
