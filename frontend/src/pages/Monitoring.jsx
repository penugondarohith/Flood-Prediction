import { useEffect, useMemo, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CircleMarker, MapContainer, TileLayer, useMapEvents } from "react-leaflet";
import { api } from "../services/api";

function CoordinatePicker({ onPick }) {
  useMapEvents({
    click(event) {
      onPick(event.latlng.lat.toFixed(5), event.latlng.lng.toFixed(5));
    },
  });
  return null;
}

export default function Monitoring() {
  const [locations, setLocations] = useState([]);
  const [status, setStatus] = useState(null);
  const [sources, setSources] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [history, setHistory] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [variable, setVariable] = useState("");
  const [alertStatus, setAlertStatus] = useState("active");
  const [alertState, setAlertState] = useState("");
  const [locationName, setLocationName] = useState("");
  const [stateName, setStateName] = useState("");
  const [district, setDistrict] = useState("");
  const [latitude, setLatitude] = useState("22.5937");
  const [longitude, setLongitude] = useState("78.9629");
  const [operatorToken, setOperatorToken] = useState(sessionStorage.getItem("monitoringOperatorToken") || "");
  const [loading, setLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [alertsLoading, setAlertsLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [busyAlertId, setBusyAlertId] = useState(null);
  const [error, setError] = useState("");
  const [alertsError, setAlertsError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadSnapshot() {
    setError("");
    try {
      const [locationResult, statusResult, sourceResult] = await Promise.all([
        api.monitoringLocations(),
        api.monitoringStatus(),
        api.monitoringSources(),
      ]);
      setLocations(locationResult.locations || []);
      setStatus(statusResult);
      setSources(sourceResult.sources || []);
      setSelectedId((previous) => previous || String(locationResult.locations?.[0]?.id || ""));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadHistory(locationId) {
    if (!locationId) {
      setHistory([]);
      return;
    }
    setHistoryLoading(true);
    try {
      const result = await api.monitoringHistory(locationId);
      setHistory(result.records || []);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    loadSnapshot();
    const timer = window.setInterval(loadSnapshot, 60000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    loadHistory(selectedId);
    const timer = window.setInterval(() => loadHistory(selectedId), 60000);
    return () => window.clearInterval(timer);
  }, [selectedId]);
  useEffect(() => {
    let active = true;
    setAlertsLoading(true);
    setAlertsError("");
    api.monitoringAlerts({
      status: alertStatus,
      ...(alertState ? { state: alertState } : {}),
    })
      .then((result) => {
        if (active) setAlerts(result.alerts || []);
      })
      .catch((requestError) => {
        if (active) setAlertsError(requestError.message);
      })
      .finally(() => {
        if (active) setAlertsLoading(false);
      });
    return () => { active = false; };
  }, [alertStatus, alertState]);

  const variables = useMemo(
    () => [...new Set(history.map((record) => record.variable_name))].sort(),
    [history],
  );
  const selectedVariable = variables.includes(variable) ? variable : (variables[0] || "");
  const chartData = history
    .filter((record) => record.variable_name === selectedVariable)
    .map((record) => ({
      timestamp: record.observation_timestamp,
      value: record.value,
      unit: record.unit,
      dataKind: record.data_kind,
      source: record.source_id,
    }));
  const selectedLocation = locations.find((location) => String(location.id) === selectedId);

  function saveToken(event) {
    event.preventDefault();
    if (operatorToken.trim()) {
      sessionStorage.setItem("monitoringOperatorToken", operatorToken.trim());
      setNotice("Operator token saved for this browser tab only.");
    } else {
      sessionStorage.removeItem("monitoringOperatorToken");
      setNotice("Operator token cleared from this browser tab.");
    }
  }

  async function addLocation(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await api.addMonitoringLocation({
        name: locationName,
        state: stateName,
        district,
        latitude: Number(latitude),
        longitude: Number(longitude),
      });
      setLocationName("");
      setNotice("Monitoring location added.");
      await loadSnapshot();
      setSelectedId(String(result.location.id));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function refreshLocation(locationId) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await api.refreshMonitoringLocation(locationId);
      setNotice(`${result.records_saved} provider records saved. ${result.note || ""}`);
      await loadSnapshot();
      await loadHistory(String(locationId));
    } catch (requestError) {
      setError(requestError.message);
      await loadSnapshot();
    } finally {
      setBusy(false);
    }
  }

  async function refreshAll() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await api.refreshAllMonitoringLocations();
      setNotice(`Refresh finished: ${result.succeeded} succeeded, ${result.failed} failed.`);
      await loadSnapshot();
      if (selectedId) await loadHistory(selectedId);
    } catch (requestError) {
      setError(requestError.message);
      await loadSnapshot();
    } finally {
      setBusy(false);
    }
  }

  async function removeLocation(locationId) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api.removeMonitoringLocation(locationId);
      setNotice("Location removed from active monitoring; stored history is retained.");
      if (String(locationId) === selectedId) setSelectedId("");
      await loadSnapshot();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function acknowledgeAlert(alertId) {
    setBusyAlertId(alertId);
    setError("");
    setNotice("");
    try {
      await api.acknowledgeMonitoringAlert(alertId);
      setNotice("Alert acknowledged.");
      const result = await api.monitoringAlerts({
        status: alertStatus,
        ...(alertState ? { state: alertState } : {}),
      });
      setAlerts(result.alerts || []);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyAlertId(null);
    }
  }

  return (
    <div>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Environmental monitoring and advisory signals</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Monitoring &amp; Alerts</h1>
        <p className="mt-2 text-sm text-slate-600">
          Persisted local monitoring locations, provider estimates, forecasts, retrieval history, and freshness status.
          No unverified flood-risk classification is generated.
        </p>
      </header>

      {error && <p role="alert" className="mb-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {notice && <p role="status" className="mb-4 rounded border border-teal-200 bg-teal-50 p-3 text-sm text-teal-900">{notice}</p>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          ["Active locations", status?.status?.active_locations ?? (loading ? "…" : "Unavailable")],
          ["Stale locations", status?.status?.stale_location_count ?? (loading ? "…" : "Unavailable")],
          ["Collection schedule", status?.scheduler?.enabled ? "Enabled" : "Manual / disabled"],
          ["Scheduler process", status?.scheduler?.running ? "Running" : "Not running"],
        ].map(([label, value]) => (
          <section key={label} className="rounded-lg bg-white p-4 shadow-sm">
            <p className="text-sm text-slate-500">{label}</p>
            <p className="mt-1 text-xl font-semibold text-navy">{value}</p>
          </section>
        ))}
      </div>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <h2 className="font-semibold text-navy">Operator access</h2>
        <p className="mt-1 text-sm text-slate-600">
          Production write actions require the backend&apos;s MONITORING_API_TOKEN. This token is kept in this tab&apos;s session storage and is not embedded in the frontend build.
        </p>
        <form onSubmit={saveToken} className="mt-3 flex flex-wrap gap-2">
          <input aria-label="Monitoring operator token" type="password" autoComplete="off" value={operatorToken} onChange={(event) => setOperatorToken(event.target.value)} placeholder="Operator token (optional locally)" className="min-w-0 flex-1 rounded border px-3 py-2" />
          <button className="rounded border border-slate-300 px-4 py-2 text-sm">Save for this tab</button>
        </form>
      </section>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <section className="rounded-lg bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-semibold text-navy">Add a monitoring location</h2>
              <p className="mt-1 text-sm text-slate-600">Choose a point on the map or enter approximate India coordinates.</p>
            </div>
            <button type="button" disabled={busy || !locations.length} onClick={refreshAll} className="rounded bg-aqua px-3 py-2 text-sm text-white disabled:opacity-50">
              {busy ? "Working..." : "Refresh all"}
            </button>
          </div>
          <form onSubmit={addLocation} className="mt-4 grid gap-3 sm:grid-cols-2">
            <label className="text-sm">Location name<input required maxLength="120" value={locationName} onChange={(event) => setLocationName(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
            <label className="text-sm">State / union territory<input maxLength="120" value={stateName} onChange={(event) => setStateName(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
            <label className="text-sm">District<input maxLength="120" value={district} onChange={(event) => setDistrict(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
            <div className="grid grid-cols-2 gap-2">
              <label className="text-sm">Latitude<input required type="number" step="any" min="6" max="38" value={latitude} onChange={(event) => setLatitude(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
              <label className="text-sm">Longitude<input required type="number" step="any" min="68" max="98" value={longitude} onChange={(event) => setLongitude(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
            </div>
            <button disabled={busy} className="rounded bg-navy px-4 py-2 text-white disabled:opacity-50">Add location</button>
          </form>
          <div className="mt-4 h-64 overflow-hidden rounded border">
            <MapContainer center={[22.5937, 78.9629]} zoom={5} scrollWheelZoom className="h-full w-full">
              <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              <CoordinatePicker onPick={(lat, lon) => { setLatitude(lat); setLongitude(lon); }} />
              {locations.map((location) => (
                <CircleMarker key={location.id} center={[location.latitude, location.longitude]} radius={7} pathOptions={{ color: "#0f766e", fillColor: "#2dd4bf", fillOpacity: 0.8 }}>
                  <Popup>{location.name} · monitored location</Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>
        </section>

        <section className="rounded-lg bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-semibold text-navy">Saved locations</h2>
            <button type="button" onClick={loadSnapshot} className="text-sm text-aqua underline">Reload</button>
          </div>
          {loading && <p className="mt-3 text-sm text-slate-500">Loading locations…</p>}
          {!loading && !locations.length && <p className="mt-3 rounded bg-slate-50 p-4 text-sm text-slate-600">No locations are being monitored. Add one to begin saving provider-returned data.</p>}
          <div className="mt-3 space-y-3">
            {locations.map((location) => (
              <article key={location.id} className={`rounded border p-3 ${String(location.id) === selectedId ? "border-aqua bg-cyan-50" : "border-slate-200"}`}>
                <button type="button" onClick={() => setSelectedId(String(location.id))} className="w-full text-left">
                  <span className="font-medium text-navy">{location.name}</span>
                  <span className="block text-xs text-slate-500">{location.state || "State not recorded"} · {location.latitude.toFixed(4)}, {location.longitude.toFixed(4)}</span>
                  <span className="mt-1 block text-xs text-slate-600">
                    {location.latest_observation_timestamp ? `Latest data ${location.observation_age_minutes?.toFixed(0) ?? "?"} min ago` : "No saved measurements"}
                    {location.is_stale ? " · stale / unavailable" : " · current within configured age"}
                  </span>
                </button>
                <div className="mt-2 flex gap-2">
                  <button type="button" disabled={busy} onClick={() => refreshLocation(location.id)} className="rounded border px-3 py-1 text-xs disabled:opacity-50">Refresh now</button>
                  <button type="button" disabled={busy} onClick={() => removeLocation(location.id)} className="rounded border border-red-200 px-3 py-1 text-xs text-red-700 disabled:opacity-50">Remove</button>
                </div>
              </article>
            ))}
          </div>
        </section>
      </div>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-semibold text-navy">Persisted environmental history</h2>
            <p className="mt-1 text-sm text-slate-600">Persisted current estimates, forecasts, and modelled river discharge retain separate data-kind labels.</p>
          </div>
          <label className="text-sm">Variable
            <select value={selectedVariable} onChange={(event) => setVariable(event.target.value)} className="ml-2 rounded border px-3 py-2" disabled={!variables.length}>
              {variables.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </label>
        </div>
        {!selectedLocation && <p className="mt-4 rounded bg-slate-50 p-4 text-sm text-slate-600">Select a saved location to view its persisted time series.</p>}
        {historyLoading && <p className="mt-4 text-sm text-slate-500">Loading environmental history…</p>}
        {selectedLocation && !historyLoading && !chartData.length && <p className="mt-4 rounded bg-slate-50 p-4 text-sm text-slate-600">No environmental history has been collected for this location yet.</p>}
        {chartData.length > 0 && (
          <>
            <p className="mt-3 text-xs text-slate-500">{chartData.length} returned records · unit: {chartData[0].unit || "provider unit not supplied"} · data source and kind are shown in the tooltip.</p>
            <div className="mt-3 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="timestamp" tick={{ fontSize: 10 }} /><YAxis /><Tooltip formatter={(value, _name, item) => [`${value} ${item.payload.unit}`, `${item.payload.dataKind} · ${item.payload.source}`]} /><Line type="monotone" dataKey="value" name={selectedVariable} stroke="#0EA5A8" dot={false} /></LineChart>
              </ResponsiveContainer>
            </div>
          </>
        )}
      </section>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="font-semibold text-navy">Monitoring alerts</h2>
            <p className="mt-1 text-sm text-slate-600">Provider and freshness signals are advisory; they are not official warnings or model-generated flood-risk classifications.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <label className="text-sm">Status
              <select value={alertStatus} onChange={(event) => setAlertStatus(event.target.value)} className="ml-2 rounded border px-3 py-2">
                <option value="active">Active</option>
                <option value="acknowledged">Acknowledged</option>
              </select>
            </label>
            <label className="text-sm">State
              <input value={alertState} onChange={(event) => setAlertState(event.target.value)} placeholder="All states" className="ml-2 rounded border px-3 py-2" />
            </label>
          </div>
        </div>
        {alertsError && <p role="alert" className="mt-3 rounded bg-red-50 p-3 text-sm text-red-800">{alertsError}</p>}
        {alertsLoading && <p className="mt-3 text-sm text-slate-500">Loading monitoring alerts…</p>}
        {!alertsLoading && !alertsError && !alerts.length && <p className="mt-3 rounded bg-slate-50 p-4 text-sm text-slate-600">No {alertStatus} monitoring alerts match these filters.</p>}
        <div className="mt-3 space-y-3">
          {alerts.map((alert) => (
            <article key={alert.id} className="rounded border border-slate-200 p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{alert.severity} · {alert.alert_category.replaceAll("_", " ")}</p>
                  <h3 className="mt-1 font-semibold text-navy">{alert.location_name || "System-wide provider"}</h3>
                  <p className="mt-2 text-sm text-slate-700">{alert.explanation}</p>
                </div>
                {alert.status === "active" && (
                  <button type="button" disabled={busyAlertId === alert.id} onClick={() => acknowledgeAlert(alert.id)} className="rounded border border-slate-300 px-3 py-2 text-sm disabled:opacity-50">
                    {busyAlertId === alert.id ? "Saving…" : "Acknowledge"}
                  </button>
                )}
              </div>
              <p className="mt-3 text-xs text-slate-500">
                {alert.created_at} · {alert.state || "State unavailable"} · {alert.source_id || "Local availability check"}
                {alert.trigger_value != null && ` · ${alert.trigger_measurement}: ${alert.trigger_value} ${alert.unit || ""}`}
              </p>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-semibold text-navy">Configured data sources</h2>
        </div>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead><tr className="border-b text-xs uppercase text-slate-500"><th className="py-2">Source</th><th>Mode</th><th>Status</th><th>Last success</th></tr></thead>
            <tbody>{sources.map((source) => <tr key={source.source_id} className="border-b last:border-0"><td className="py-2"><a className="text-aqua underline" href={source.official_url} target="_blank" rel="noreferrer">{source.name}</a><span className="block text-xs text-slate-500">{source.organization}</span></td><td>{source.data_mode}</td><td>{source.status}</td><td>{source.last_successful_retrieval || "Not checked"}</td></tr>)}</tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-slate-500">IMD, NASA GPM, Sentinel-1, SRTM, WorldCover, and OSM data remain unauthenticated, not downloaded, or otherwise unavailable until verified. Open-Meteo river discharge is modelled and is not a gauge reading.</p>
      </section>
    </div>
  );
}
