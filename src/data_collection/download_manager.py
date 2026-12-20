import argparse
import json
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]


def run_script(name, extra_args=None):
    command = [sys.executable, str(SCRIPT_DIR / name)]
    command.extend(extra_args or [])
    return subprocess.run(command, cwd=PROJECT_ROOT).returncode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "dataset",
        nargs="?",
        choices=["all", "rainfall", "dem", "sentinel1", "landcover", "rivers", "flood-events"],
        default="all",
    )
    parser.add_argument("--url")
    parser.add_argument("--filename")
    args = parser.parse_args()

    scripts = {
        "rainfall": ("download_rainfall.py", []),
        "dem": ("download_dem.py", ["--url", args.url] if args.url else []),
        "sentinel1": ("download_sentinel1.py", ["--url", args.url] if args.url else []),
        "landcover": ("download_landcover.py", ["--url", args.url] if args.url else []),
        "rivers": ("download_rivers.py", ["--url", args.url] if args.url else []),
        "flood-events": ("download_flood_events.py", ["--url", args.url] if args.url else []),
    }

    if args.dataset == "all":
        print("Master download does not auto-run authenticated or unverified sources.")
        print("Running the public OSM river download is available with: download_manager.py rivers")
        return run_script("download_rainfall.py")

    script, extra = scripts[args.dataset]
    if args.filename:
        extra += ["--filename", args.filename]
    return run_script(script, extra)


if __name__ == "__main__":
    raise SystemExit(main())
