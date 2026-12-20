import hashlib
import os
import time
from pathlib import Path

import requests


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url, destination, timeout=60, retries=3, headers=None, allow_resume=True):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return {
            "status": "DUPLICATE",
            "path": str(destination),
            "size": destination.stat().st_size,
            "sha256": sha256_file(destination),
        }
    if not url:
        return {"status": "FAILED", "path": str(destination), "error": "No verified direct download URL"}

    for attempt in range(1, retries + 1):
        partial = destination.with_suffix(destination.suffix + ".partial")
        downloaded = partial.stat().st_size if allow_resume and partial.exists() else 0
        request_headers = dict(headers or {})
        if downloaded:
            request_headers["Range"] = f"bytes={downloaded}-"

        try:
            with requests.get(url, stream=True, timeout=timeout, headers=request_headers) as response:
                if response.status_code == 416:
                    partial.replace(destination)
                    break
                response.raise_for_status()
                mode = "ab" if downloaded and response.status_code == 206 else "wb"
                with partial.open(mode) as handle:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            handle.write(chunk)

            if partial.stat().st_size > 0:
                partial.replace(destination)
                return {
                    "status": "DOWNLOADED",
                    "path": str(destination),
                    "size": destination.stat().st_size,
                    "sha256": sha256_file(destination),
                }
            return {"status": "FAILED", "path": str(destination), "error": "Downloaded file has zero bytes"}
        except (requests.RequestException, OSError) as error:
            if attempt == retries:
                return {"status": "FAILED", "path": str(destination), "error": str(error)}
            time.sleep(2 ** attempt)

    if destination.exists():
        return {
            "status": "DOWNLOADED",
            "path": str(destination),
            "size": destination.stat().st_size,
            "sha256": sha256_file(destination),
        }
    return {"status": "FAILED", "path": str(destination), "error": "Interrupted download could not be recovered"}
