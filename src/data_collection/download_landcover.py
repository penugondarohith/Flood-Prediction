import argparse
from pathlib import Path

from download_utils import download_file


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", default="data/raw/landcover")
    parser.add_argument("--filename", default="esa-worldcover-tile.tif")
    args = parser.parse_args()
    print(download_file(args.url, Path(args.output) / args.filename))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
