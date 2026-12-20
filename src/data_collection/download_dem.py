import argparse
from pathlib import Path

from download_utils import download_file


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="Verified SRTM GeoTIFF URL")
    parser.add_argument("--output", default="data/raw/elevation")
    args = parser.parse_args()
    print(download_file(args.url, Path(args.output) / "srtm-tile.tif"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
