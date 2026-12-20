import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class MonitoringStore:
    def __init__(self, database_path):
        self.database_path = str(database_path)

    def connect(self):
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 15000")
        return connection

    def initialize(self):
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS monitoring_locations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    state TEXT,
                    district TEXT,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    coordinate_key TEXT NOT NULL UNIQUE,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_success_at TEXT,
                    last_error TEXT
                );
                CREATE TABLE IF NOT EXISTS environmental_observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id INTEGER NOT NULL REFERENCES monitoring_locations(id),
                    source_id TEXT NOT NULL,
                    variable_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT,
                    observation_timestamp TEXT NOT NULL,
                    retrieval_timestamp TEXT NOT NULL,
                    data_kind TEXT NOT NULL,
                    data_quality TEXT NOT NULL,
                    UNIQUE(location_id, source_id, variable_name, observation_timestamp, data_kind)
                );
                CREATE INDEX IF NOT EXISTS ix_env_location_time
                    ON environmental_observations(location_id, observation_timestamp DESC);
                CREATE TABLE IF NOT EXISTS risk_assessments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id INTEGER NOT NULL REFERENCES monitoring_locations(id),
                    model_version TEXT NOT NULL,
                    classification INTEGER NOT NULL,
                    probability REAL NOT NULL,
                    risk_category TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    provenance_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id INTEGER REFERENCES monitoring_locations(id),
                    alert_category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    trigger_measurement TEXT,
                    trigger_value REAL,
                    unit TEXT,
                    source_id TEXT,
                    fingerprint TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL,
                    acknowledged_at TEXT
                );
                CREATE INDEX IF NOT EXISTS ix_alerts_status_created
                    ON alerts(status, created_at DESC);
                CREATE TABLE IF NOT EXISTS data_sources (
                    source_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    organization TEXT NOT NULL,
                    official_url TEXT NOT NULL,
                    data_mode TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'NOT_CHECKED'
                );
                CREATE TABLE IF NOT EXISTS data_retrieval_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id INTEGER REFERENCES monitoring_locations(id),
                    source_id TEXT NOT NULL,
                    attempted_at TEXT NOT NULL,
                    succeeded INTEGER NOT NULL,
                    records_saved INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT
                );
                CREATE INDEX IF NOT EXISTS ix_retrieval_source_time
                    ON data_retrieval_logs(source_id, attempted_at DESC);
                CREATE TABLE IF NOT EXISTS monitoring_scheduler_state (
                    id INTEGER PRIMARY KEY CHECK(id = 1),
                    next_run_at TEXT,
                    lease_until TEXT
                );
                INSERT OR IGNORE INTO monitoring_scheduler_state(id, next_run_at, lease_until)
                    VALUES (1, NULL, NULL);
                """
            )
            sources = [
                (
                    "open-meteo-forecast", "Open-Meteo forecast/current API", "Open-Meteo",
                    "https://api.open-meteo.com/v1/forecast",
                    "Current weather-model estimates and forecasts",
                ),
                (
                    "open-meteo-archive", "Open-Meteo historical weather API", "Open-Meteo",
                    "https://archive-api.open-meteo.com/v1/archive",
                    "Historical reanalysis; not direct station observation",
                ),
                (
                    "open-meteo-flood", "Open-Meteo Flood API", "Open-Meteo",
                    "https://flood-api.open-meteo.com/v1/flood",
                    "Modelled river discharge estimates/forecasts",
                ),
                (
                    "nasa-gpm", "NASA GPM IMERG", "NASA",
                    "https://gpm.nasa.gov/data/imerg",
                    "Satellite precipitation; authentication and acquisition pending",
                ),
                (
                    "imd", "India Meteorological Department", "IMD",
                    "https://mausam.imd.gov.in/",
                    "Official weather source; machine API access pending verification",
                ),
                (
                    "copernicus-sentinel1", "Sentinel-1", "ESA/Copernicus",
                    "https://dataspace.copernicus.eu/",
                    "Satellite radar scenes; authentication/acquisition pending",
                ),
                (
                    "usgs-srtm", "SRTM DEM", "USGS",
                    "https://earthexplorer.usgs.gov/",
                    "Static elevation tiles; not downloaded",
                ),
                (
                    "esa-worldcover", "ESA WorldCover", "ESA",
                    "https://esa-worldcover.org/en/data-access",
                    "Static land-cover tiles; not downloaded",
                ),
                (
                    "openstreetmap-waterways", "OpenStreetMap waterways", "Geofabrik/OSM",
                    "https://download.geofabrik.de/asia/india-latest.osm.pbf",
                    "Vector map extract; not downloaded",
                ),
            ]
            connection.executemany(
                "INSERT OR IGNORE INTO data_sources(source_id,name,organization,official_url,data_mode) VALUES (?,?,?,?,?)",
                sources,
            )

    def add_location(self, name, latitude, longitude, state="", district=""):
        now = utc_now()
        coordinate_key = f"{latitude:.6f},{longitude:.6f}"
        with self.connect() as connection:
            existing = connection.execute(
                "SELECT id, is_active FROM monitoring_locations WHERE coordinate_key=?",
                (coordinate_key,),
            ).fetchone()
            if existing and existing["is_active"]:
                raise sqlite3.IntegrityError(
                    "UNIQUE constraint failed: monitoring_locations.coordinate_key"
                )
            if existing:
                connection.execute(
                    """UPDATE monitoring_locations SET name=?,state=?,district=?,latitude=?,
                    longitude=?,is_active=1,updated_at=?,last_error=NULL WHERE id=?""",
                    (name, state, district, latitude, longitude, now, existing["id"]),
                )
                return self.get_location(existing["id"], connection=connection)
            cursor = connection.execute(
                """INSERT INTO monitoring_locations
                (name,state,district,latitude,longitude,coordinate_key,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?)""",
                (name, state, district, latitude, longitude, coordinate_key, now, now),
            )
            return self.get_location(cursor.lastrowid, connection=connection)

    def get_location(self, location_id, connection=None, active_only=True):
        own_connection = connection is None
        connection = connection or self.connect()
        try:
            active_filter = " AND is_active=1" if active_only else ""
            row = connection.execute(
                f"SELECT * FROM monitoring_locations WHERE id=?{active_filter}",
                (location_id,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            if own_connection:
                connection.close()

    def remove_location(self, location_id):
        with self.connect() as connection:
            cursor = connection.execute(
                "UPDATE monitoring_locations SET is_active=0, updated_at=? WHERE id=? AND is_active=1",
                (utc_now(), location_id),
            )
            return cursor.rowcount > 0

    def list_locations(self, active_only=True):
        query = "SELECT * FROM monitoring_locations"
        if active_only:
            query += " WHERE is_active=1"
        query += " ORDER BY name COLLATE NOCASE, id"
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query).fetchall()]

    def insert_observations(self, location_id, source_id, records):
        now = utc_now()
        rows = []
        for record in records:
            if record.get("value") is None:
                continue
            try:
                value = float(record["value"])
            except (TypeError, ValueError) as error:
                raise ValueError("Environmental measurement values must be numeric.") from error
            if not math.isfinite(value):
                raise ValueError("Environmental measurement values must be finite.")
            rows.append((
                location_id, source_id, record["variable_name"], value,
                record.get("unit", ""), record["observation_timestamp"],
                record.get("retrieval_timestamp", now), record["data_kind"],
                record.get("data_quality", "provider_response"),
            ))
        if not rows:
            return 0
        with self.connect() as connection:
            before = connection.total_changes
            connection.executemany(
                """INSERT OR IGNORE INTO environmental_observations
                (location_id,source_id,variable_name,value,unit,observation_timestamp,
                 retrieval_timestamp,data_kind,data_quality)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                rows,
            )
            return connection.total_changes - before

    def latest_environmental_data(self, location_id=None, limit=500):
        query = """
            SELECT e.*, l.name AS location_name, l.state, l.district,
                   l.latitude, l.longitude
            FROM environmental_observations e
            JOIN monitoring_locations l ON l.id=e.location_id
            WHERE l.is_active=1
        """
        params = []
        if location_id is not None:
            query += " AND e.location_id=?"
            params.append(location_id)
        query += " ORDER BY e.observation_timestamp DESC, e.id DESC LIMIT ?"
        params.append(limit)
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]

    def history(self, location_id, start=None, end=None, variable=None, data_kind=None, limit=2000):
        query = "SELECT * FROM environmental_observations WHERE location_id=?"
        params = [location_id]
        if start:
            query += " AND observation_timestamp>=?"
            params.append(start)
        if end:
            query += " AND observation_timestamp<=?"
            params.append(end)
        if variable:
            query += " AND variable_name=?"
            params.append(variable)
        if data_kind:
            query += " AND data_kind=?"
            params.append(data_kind)
        query += " ORDER BY observation_timestamp ASC LIMIT ?"
        params.append(limit)
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]

    def retrieval_log(self, location_id, source_id, succeeded, records_saved=0, error_message=None):
        now = utc_now()
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO data_retrieval_logs
                (location_id,source_id,attempted_at,succeeded,records_saved,error_message)
                VALUES (?,?,?,?,?,?)""",
                (location_id, source_id, now, int(succeeded), records_saved, error_message),
            )
            connection.execute(
                "UPDATE data_sources SET status=? WHERE source_id=?",
                ("AVAILABLE" if succeeded else "UNAVAILABLE", source_id),
            )
            if succeeded and location_id is not None:
                connection.execute(
                    """UPDATE monitoring_locations
                    SET last_success_at=?, last_error=NULL, updated_at=? WHERE id=?""",
                    (now, now, location_id),
                )
            elif not succeeded and location_id is not None:
                connection.execute(
                    "UPDATE monitoring_locations SET last_error=?, updated_at=? WHERE id=?",
                    (error_message, now, location_id),
                )

    def list_sources(self):
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT s.*,
                    (SELECT MAX(attempted_at) FROM data_retrieval_logs r
                     WHERE r.source_id=s.source_id AND r.succeeded=1) AS last_successful_retrieval,
                    (SELECT MAX(attempted_at) FROM data_retrieval_logs r
                     WHERE r.source_id=s.source_id) AS last_attempt,
                    (SELECT error_message FROM data_retrieval_logs r
                     WHERE r.source_id=s.source_id ORDER BY id DESC LIMIT 1) AS last_error
                FROM data_sources s ORDER BY s.name
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def create_alert(
        self, location_id, category, severity, explanation, fingerprint,
        trigger_measurement=None, trigger_value=None, unit=None, source_id=None,
    ):
        with self.connect() as connection:
            active = connection.execute(
                """SELECT id FROM alerts WHERE location_id IS ? AND alert_category=?
                AND fingerprint=? AND status='active' LIMIT 1""",
                (location_id, category, fingerprint),
            ).fetchone()
            if active:
                return int(active["id"]), False
            cursor = connection.execute(
                """INSERT INTO alerts
                (location_id,alert_category,severity,trigger_measurement,trigger_value,unit,
                 source_id,fingerprint,explanation,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    location_id, category, severity, trigger_measurement, trigger_value,
                    unit, source_id, fingerprint, explanation, utc_now(),
                ),
            )
            return int(cursor.lastrowid), True

    def alerts(self, state=None, severity=None, status=None, limit=200):
        query = """
            SELECT a.*, l.name AS location_name, l.state, l.district,
                   l.latitude, l.longitude
            FROM alerts a LEFT JOIN monitoring_locations l ON l.id=a.location_id
            WHERE 1=1
        """
        params = []
        if state:
            query += " AND lower(l.state)=lower(?)"
            params.append(state)
        if severity:
            query += " AND a.severity=?"
            params.append(severity)
        if status:
            query += " AND a.status=?"
            params.append(status)
        query += " ORDER BY a.created_at DESC LIMIT ?"
        params.append(limit)
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]

    def acknowledge_alert(self, alert_id):
        with self.connect() as connection:
            cursor = connection.execute(
                """UPDATE alerts SET status='acknowledged', acknowledged_at=?
                WHERE id=? AND status='active'""",
                (utc_now(), alert_id),
            )
            return cursor.rowcount > 0

    def risk_assessments(self, location_id=None):
        query = "SELECT * FROM risk_assessments"
        params = []
        if location_id is not None:
            query += " WHERE location_id=?"
            params.append(location_id)
        query += " ORDER BY created_at DESC LIMIT 500"
        with self.connect() as connection:
            rows = connection.execute(query, params).fetchall()
            records = []
            for row in rows:
                record = dict(row)
                record["provenance"] = json.loads(record.pop("provenance_json"))
                records.append(record)
            return records

    def save_risk_assessment(
        self, location_id, model_version, classification, probability,
        risk_category, provenance,
    ):
        with self.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO risk_assessments
                (location_id,model_version,classification,probability,risk_category,created_at,provenance_json)
                VALUES (?,?,?,?,?,?,?)""",
                (
                    location_id, model_version, classification, probability,
                    risk_category, utc_now(), json.dumps(provenance, sort_keys=True),
                ),
            )
            return cursor.lastrowid

    def monitoring_status(self, stale_minutes):
        now = datetime.now(timezone.utc)
        locations = self.list_locations()
        stale = []
        for location in locations:
            success_at = location.get("last_success_at")
            if not success_at:
                stale.append(location["id"])
                continue
            try:
                last_success = datetime.fromisoformat(success_at.replace("Z", "+00:00"))
                if (now - last_success).total_seconds() > stale_minutes * 60:
                    stale.append(location["id"])
            except ValueError:
                stale.append(location["id"])
        with self.connect() as connection:
            scheduler = connection.execute(
                "SELECT * FROM monitoring_scheduler_state WHERE id=1"
            ).fetchone()
        return {
            "active_locations": len(locations),
            "last_successful_retrieval": max(
                (location["last_success_at"] for location in locations if location["last_success_at"]),
                default=None,
            ),
            "stale_location_ids": stale,
            "stale_location_count": len(stale),
            "scheduler_next_run_at": scheduler["next_run_at"] if scheduler else None,
            "scheduler_lease_until": scheduler["lease_until"] if scheduler else None,
        }

    def claim_scheduled_run(self, now, lease_until):
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            cursor = connection.execute(
                """UPDATE monitoring_scheduler_state
                SET lease_until=?
                WHERE id=1
                  AND (lease_until IS NULL OR lease_until < ?)
                  AND (next_run_at IS NULL OR next_run_at <= ?)""",
                (lease_until, now, now),
            )
            return cursor.rowcount == 1

    def finish_scheduled_run(self, next_run_at):
        with self.connect() as connection:
            connection.execute(
                """UPDATE monitoring_scheduler_state
                SET next_run_at=?, lease_until=NULL WHERE id=1""",
                (next_run_at,),
            )
