import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function AlertCenter() {
  const [alerts, setAlerts] = useState([]);
  const [status, setStatus] = useState("active");
  const [stateFilter, setStateFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadAlerts() {
    setLoading(true);
    setError("");
    try {
      const result = await api.monitoringAlerts({
        status,
        ...(stateFilter ? { state: stateFilter } : {}),
      });
      setAlerts(result.alerts || []);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadAlerts(); }, [status, stateFilter]);

  async function acknowledge(alertId) {
    setBusyId(alertId);
    setError("");
    setNotice("");
    try {
      await api.acknowledgeMonitoringAlert(alertId);
      setNotice("Alert acknowledged.");
      await loadAlerts();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Advisory monitoring signals</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Alert Center</h1>
        <p className="mt-2 max-w-3xl text-sm text-slate-600">
          Alerts report provider failures, missing/stale measurements, or optional operator-configured rainfall estimate triggers.
          They are not official emergency warnings or ML-derived flood-risk classifications.
        </p>
      </header>

      <section className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
        <strong>Advisory only.</strong> Use authorized government and emergency-management channels for public-safety decisions.
        Rainfall trigger settings are unset by default and do not establish flood risk.
      </section>

      <div className="mt-5 flex flex-wrap items-end gap-3 rounded-lg bg-white p-4 shadow-sm">
        <label className="text-sm">Alert state
          <select value={status} onChange={(event) => setStatus(event.target.value)} className="mt-1 block rounded border px-3 py-2">
            <option value="active">Active</option>
            <option value="acknowledged">Acknowledged</option>
          </select>
        </label>
        <label className="text-sm">State / union territory
          <input value={stateFilter} onChange={(event) => setStateFilter(event.target.value)} placeholder="All locations" className="mt-1 block rounded border px-3 py-2" />
        </label>
        <button type="button" onClick={loadAlerts} className="rounded border border-slate-300 px-4 py-2 text-sm">Refresh list</button>
      </div>

      {error && <p role="alert" className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {notice && <p role="status" className="mt-4 rounded border border-teal-200 bg-teal-50 p-3 text-sm text-teal-900">{notice}</p>}
      {loading && <p className="mt-4 rounded bg-white p-5 text-sm text-slate-600">Loading alerts…</p>}
      {!loading && !error && !alerts.length && <p className="mt-4 rounded border border-slate-200 bg-white p-5 text-sm text-slate-600">No {status} monitoring alerts match these filters.</p>}

      <div className="mt-4 space-y-3">
        {alerts.map((alert) => (
          <article key={alert.id} className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{alert.severity} · {alert.alert_category.replaceAll("_", " ")}</p>
                <h2 className="mt-1 font-semibold text-navy">{alert.location_name || "System-wide provider"}</h2>
                <p className="mt-2 text-sm text-slate-700">{alert.explanation}</p>
              </div>
              {alert.status === "active" && (
                <button type="button" disabled={busyId === alert.id} onClick={() => acknowledge(alert.id)} className="rounded border border-slate-300 px-3 py-2 text-sm disabled:opacity-50">
                  {busyId === alert.id ? "Saving…" : "Acknowledge"}
                </button>
              )}
            </div>
            <dl className="mt-3 grid gap-2 text-xs text-slate-500 sm:grid-cols-2 lg:grid-cols-4">
              <div><dt className="font-medium">Created</dt><dd>{alert.created_at}</dd></div>
              <div><dt className="font-medium">Location</dt><dd>{alert.state || "State unavailable"}{alert.latitude != null ? ` · ${alert.latitude}, ${alert.longitude}` : ""}</dd></div>
              <div><dt className="font-medium">Trigger</dt><dd>{alert.trigger_measurement || "Status signal"}{alert.trigger_value != null ? ` · ${alert.trigger_value} ${alert.unit || ""}` : ""}</dd></div>
              <div><dt className="font-medium">Source</dt><dd>{alert.source_id || "Local availability check"} · {alert.status}</dd></div>
            </dl>
          </article>
        ))}
      </div>
    </div>
  );
}
