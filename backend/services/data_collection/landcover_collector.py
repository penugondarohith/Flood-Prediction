def collect_landcover(*args, **kwargs):
    return {
        "ok": False,
        "status": "PENDING",
        "reason": "No verified ESA WorldCover tile has been selected.",
    }
