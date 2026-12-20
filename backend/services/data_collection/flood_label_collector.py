def collect_flood_labels(*args, **kwargs):
    return {
        "ok": False,
        "status": "PENDING",
        "reason": "No verified historical flood extent or label provenance has been established.",
    }
