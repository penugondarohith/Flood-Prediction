import logging
import os
import threading
from datetime import datetime, timedelta, timezone

from .monitoring_store import MonitoringStore, utc_now

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_thread = None
_state = {
    "enabled": False,
    "running": False,
    "started_at": None,
    "last_run_at": None,
    "last_result": None,
    "last_error": None,
}


def _utc_datetime():
    return datetime.now(timezone.utc)


def _run_scheduler(app):
    global _state
    interval = app.config["MONITORING_COLLECTION_INTERVAL_SECONDS"]
    lease_seconds = max(interval * 2, 300)
    while True:
        now = _utc_datetime()
        try:
            with app.app_context():
                store = MonitoringStore(app.config["MONITORING_DATABASE_PATH"])
                claimed = store.claim_scheduled_run(
                    now.isoformat(timespec="seconds"),
                    (now + timedelta(seconds=lease_seconds)).isoformat(timespec="seconds"),
                )
                if claimed:
                    from .monitoring_collector import refresh_all_locations

                    result = refresh_all_locations()
                    next_run = (_utc_datetime() + timedelta(seconds=interval)).isoformat(timespec="seconds")
                    store.finish_scheduled_run(next_run)
                    with _lock:
                        _state.update({
                            "last_run_at": utc_now(),
                            "last_result": result,
                            "last_error": None,
                        })
        except Exception as error:
            logger.exception("Scheduled environmental monitoring run failed")
            with _lock:
                _state["last_error"] = str(error)
        threading.Event().wait(min(5, max(1, interval)))


def start_scheduler(app):
    global _thread, _state
    if not app.config.get("MONITORING_ENABLE_SCHEDULER"):
        with _lock:
            _state["enabled"] = False
        return False
    if app.config.get("DEBUG") and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return False
    with _lock:
        if _thread and _thread.is_alive():
            return True
        _state.update({
            "enabled": True,
            "running": True,
            "started_at": utc_now(),
            "last_error": None,
        })
        _thread = threading.Thread(
            target=_run_scheduler,
            args=(app,),
            name="environmental-monitoring-scheduler",
            daemon=True,
        )
        _thread.start()
    return True


def scheduler_status():
    with _lock:
        return dict(_state)
