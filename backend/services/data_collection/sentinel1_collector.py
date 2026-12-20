def collect_sentinel1(*args, **kwargs):
    return {
        "ok": False,
        "status": "ACCESS_REQUIRED",
        "reason": "Copernicus credentials and explicit acquisition criteria are required.",
    }
