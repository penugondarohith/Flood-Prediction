import argparse
from pathlib import Path

from download_utils import download_file


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="")
    parser.add_argument("--output", default="data/raw/rainfall")
    args = parser.parse_args()
    destination = Path(args.output) / "imd-rainfall.bin"
    if not args.url:
        print("IMD direct file URL could not be identified. Use the official source and provide a verified --url.")
        print("Official source: https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html")
        return 2
    print(download_file(args.url, destination))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
