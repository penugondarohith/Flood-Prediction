import argparse
import os
from pathlib import Path

from download_utils import download_file


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", default="data/raw/sentinel1")
    parser.add_argument("--filename", default="sentinel1-product.zip")
    args = parser.parse_args()
    token = os.getenv("COPERNICUS_ACCESS_TOKEN")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    if not token:
        print("COPERNICUS_ACCESS_TOKEN is not set. This download requires Copernicus authentication.")
        return 2
    print(download_file(args.url, Path(args.output) / args.filename, headers=headers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
