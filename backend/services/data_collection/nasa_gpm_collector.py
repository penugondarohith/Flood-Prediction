def collect_gpm(*args, **kwargs):
    return {
        "ok": False,
        "status": "ACCESS_REQUIRED",
        "reason": "NASA Earthdata authentication and an actual granule selection are required.",
    }
