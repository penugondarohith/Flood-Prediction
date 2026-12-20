def collect_dem(*args, **kwargs):
    return {
        "ok": False,
        "status": "PENDING",
        "reason": "No verified SRTM tiles or a supported USGS download mechanism have been configured.",
    }
