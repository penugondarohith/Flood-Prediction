import { useEffect, useMemo, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { api } from "../services/api";
import { useApi } from "../hooks/useApi";

function EmptyState({ children }) {
  return <p className="rounded bg-slate-50 p-4 text-sm text-slate-600">{children}</p>;
}

export default function Analytics() {
  const historical = useApi(api.historicalFloods);
  const models = useApi(api.floodModelStatus);
  const risk = useApi(api.monitoringRiskAssessments);
  const locations = useApi(api.monitoringLocations);
  const datasets = useApi(api.datasetSummary);
  const [selectedLocationId, setSelectedLocationId] = useState("");
  const [history, setHistory] = useState([]);
  const [historyError, setHistoryError] = useState("");
  const [historyLoading, setHistoryLoading] = useState(false);
  const [selectedVariable, setSelectedVariable] = useState("");

  useEffect(() => {
    const availableLocations = locations.data?.locations || [];
    if (!selectedLocationId && availableLocations.length) {
      setSelectedLocationId(String(availableLocations[0].id));
    }
  }, [locations.data, selectedLocationId]);

  useEffect(() => {
    let active = true;
    if (!selectedLocationId) {
      setHistory([]);
      setHistoryError("");
      return () => { active = false; };
    }
    setHistoryLoading(true);
    setHistoryError("");
    api.monitoringHistory(selectedLocationId)
      .then((result) => {
        if (active) setHistory(result.records || []);
      })
      .catch((error) => {
        if (active) setHistoryError(error.message);
      })
      .finally(() => {
        if (active) setHistoryLoading(false);
      });
    return () => { active = false; };
  }, [selectedLocationId]);

  const events = historical.data?.events || [];
  const eventTrends = useMemo(() => {
    const counts = new Map();
    for (const event of events) {
      const year = event.event_date?.slice(0, 4);
      if (year) counts.set(year, (counts.get(year) || 0) + 1);
    }
    return [...counts.entries()]
      .sort(([left], [right]) => left.localeCompare(right))
      .map(([year, eventsCount]) => ({ year, events: eventsCount }));
  }, [events]);
  const stateCounts = useMemo(() => {
    const counts = new Map();
    for (const event of events) {
      if (event.state) counts.set(event.state, (counts.get(event.state) || 0) + 1);
    }
    return [...counts.entries()]
      .sort(([, left], [, right]) => right - left)
      .map(([state, eventsCount]) => ({ state, events: eventsCount }));
  }, [events]);
  const districtCounts = useMemo(() => {
    const counts = new Map();
    for (const event of events) {
      if (event.district) counts.set(event.district, (counts.get(event.district) || 0) + 1);
    }
    return [...counts.entries()]
      .sort(([, left], [, right]) => right - left)
      .map(([district, eventsCount]) => ({ district, events: eventsCount }));
  }, [events]);

  const historyVariables = useMemo(
    () => [...new Set(history.map((record) => record.variable_name))].sort(),
    [history],
  );
  const variable = historyVariables.includes(selectedVariable) ? selectedVariable : (historyVariables[0] || "");
  const trend = history
    .filter((record) => record.variable_name === variable)
    .map((record) => ({
      timestamp: record.observation_timestamp,
      value: record.value,
      unit: record.unit || "",
      dataKind: record.data_kind,
      source: record.source_id,
    }));

  const assessments = risk.data?.risk_assessments || [];
  const predictionCounts = [
    { classification: "Flood class", assessments: assessments.filter((item) => item.classification === 1).length },
    { classification: "Non-flood class", assessments: assessments.filter((item) => item.classification === 0).length },
  ].filter((item) => item.assessments > 0);
  const riskTierCounts = assessments.reduce((counts, item) => {
    const category = String(item.risk_category || "Uncategorized");
    const key = ["high", "moderate", "low"].find((tier) => category.trim().toLowerCase() === tier) || "Uncategorized";
    counts[key] = (counts[key] || 0) + 1;
    return counts;
  }, {});
  const modelList = models.data ? Object.values(models.data) : [];

  return (
    <div>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Verified records and model evidence</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Analytics</h1>
        <p className="mt-2 text-sm text-slate-600">
          Charts use returned historical records, monitoring history, and saved model assessments only.
          No risk tiers or prediction statistics are inferred from missing data.
        </p>
      </header>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <article className="rounded-lg border bg-white p-4 shadow-sm">
          <p className="text-sm text-slate-500">Verified historical event records</p>
          <p className="mt-2 text-2xl font-bold text-navy">{historical.data?.count ?? (historical.loading ? "…" : "Unavailable")}</p>
          <p className="mt-1 text-xs text-slate-500">Source-attributed event catalogue</p>
        </article>
        <article className="rounded-lg border bg-white p-4 shadow-sm">
          <p className="text-sm text-slate-500">Saved model assessments</p>
          <p className="mt-2 text-2xl font-bold text-navy">{risk.data?.risk_assessments?.length ?? (risk.loading ? "…" : "Unavailable")}</p>
          <p className="mt-1 text-xs text-slate-500">Recorded only after model validation</p>
        </article>
        <article className="rounded-lg border bg-white p-4 shadow-sm">
          <p className="text-sm text-slate-500">Verified datasets</p>
          <p className="mt-2 text-2xl font-bold text-navy">{datasets.data?.verified ?? (datasets.loading ? "…" : "Unavailable")}</p>
          <p className="mt-1 text-xs text-slate-500">Inventory verification status</p>
        </article>
        <article className="rounded-lg border bg-white p-4 shadow-sm">
          <p className="text-sm text-slate-500">Current flood model</p>
          <p className="mt-2 text-2xl font-bold text-navy">
            {models.loading ? "…" : models.error ? "Unavailable" : (models.data?.current_flood?.available ? "Available" : "Unavailable")}
          </p>
          <p className="mt-1 text-xs text-slate-500">No substitute metrics are generated</p>
        </article>
      </section>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <section className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Historical event trend</h2>
          {historical.error && <p role="alert" className="mt-3 text-sm text-red-700">{historical.error}</p>}
          {historical.loading && <p className="mt-3 text-sm text-slate-500">Loading source records…</p>}
          {!historical.loading && !eventTrends.length && <EmptyState>No verified historical event records are available to chart.</EmptyState>}
          {eventTrends.length > 0 && (
            <div className="mt-4 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={eventTrends}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="year" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="events" name="Source records" fill="#0EA5A8" /></BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Historical records by state</h2>
          {!stateCounts.length ? <EmptyState>State comparisons require verified event records with state values.</EmptyState> : (
            <div className="mt-4 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stateCounts}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="state" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="events" name="Source records" fill="#102A43" /></BarChart>
              </ResponsiveContainer>
            </div>
          )}
          {districtCounts.length > 0 && (
            <details className="mt-3">
              <summary className="cursor-pointer text-sm font-medium text-aqua">Show district comparison</summary>
              <ul className="mt-2 max-h-40 space-y-1 overflow-auto text-sm text-slate-600">
                {districtCounts.map(({ district, events: count }) => <li key={district}>{district}: {count} source records</li>)}
              </ul>
            </details>
          )}
        </section>
      </div>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-semibold text-navy">Environmental trends</h2>
            <p className="mt-1 text-xs text-slate-500">Persisted provider data retains source, unit, timestamp, and data-kind labels.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <select aria-label="Monitoring location" value={selectedLocationId} onChange={(event) => setSelectedLocationId(event.target.value)} className="rounded border px-3 py-2 text-sm">
              <option value="">Select monitored location</option>
              {(locations.data?.locations || []).map((location) => <option key={location.id} value={location.id}>{location.name}</option>)}
            </select>
            <select aria-label="Environmental variable" value={variable} onChange={(event) => setSelectedVariable(event.target.value)} className="rounded border px-3 py-2 text-sm" disabled={!historyVariables.length}>
              {historyVariables.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </div>
        </div>
        {locations.error && <p role="alert" className="mt-3 text-sm text-red-700">{locations.error}</p>}
        {historyError && <p role="alert" className="mt-3 text-sm text-red-700">{historyError}</p>}
        {historyLoading && <p className="mt-3 text-sm text-slate-500">Loading persisted environmental history…</p>}
        {!historyLoading && !historyError && !trend.length && <div className="mt-3"><EmptyState>Select a monitored location with stored measurements to view a trend.</EmptyState></div>}
        {trend.length > 0 && (
          <>
            <p className="mt-3 text-xs text-slate-500">{trend.length} records · unit: {trend[0].unit || "not supplied"} · data kind: provider response</p>
            <div className="mt-3 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trend}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="timestamp" tick={{ fontSize: 10 }} /><YAxis unit={trend[0].unit ? ` ${trend[0].unit}` : ""} /><Tooltip formatter={(value, _name, item) => [`${value} ${item.payload.unit}`, `${item.payload.dataKind} · ${item.payload.source}`]} /><Line type="monotone" dataKey="value" name={variable} stroke="#0EA5A8" dot={false} /></LineChart>
              </ResponsiveContainer>
            </div>
          </>
        )}
      </section>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <section className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Saved prediction statistics</h2>
          {risk.error && <p role="alert" className="mt-3 text-sm text-red-700">{risk.error}</p>}
          {predictionCounts.length === 0 && !risk.error && <div className="mt-3"><EmptyState>No validated model assessments have been saved; prediction statistics are unavailable.</EmptyState></div>}
          {predictionCounts.length > 0 && (
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={predictionCounts}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="classification" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="assessments" name="Saved assessments" fill="#F59E0B" /></BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Model validation evidence</h2>
          {models.error && <p role="alert" className="mt-3 text-sm text-red-700">{models.error}</p>}
          {!models.loading && !models.error && modelList.map((model) => (
            <article key={model.workflow} className="mt-3 border-t pt-3">
              <h3 className="font-medium capitalize text-navy">{model.workflow.replaceAll("_", " ")}</h3>
              {model.available && model.validation_metrics
                ? <pre className="mt-2 overflow-auto rounded bg-slate-50 p-3 text-xs">{JSON.stringify(model.validation_metrics, null, 2)}</pre>
                : <p className="mt-1 text-sm text-slate-600">{model.missing_requirements?.[0] || "No validation report is available."}</p>}
            </article>
          ))}
          {assessments.length > 0 && (
            <div className="mt-4">
              <h3 className="font-medium text-navy">Recorded risk labels</h3>
              <ul className="mt-2 space-y-1 text-sm text-slate-600">
                {Object.entries(riskTierCounts).map(([label, count]) => <li key={label}>{label}: {count}</li>)}
              </ul>
              <p className="mt-2 text-xs text-slate-500">Categories are displayed as recorded; this page does not infer high/moderate/low thresholds.</p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
