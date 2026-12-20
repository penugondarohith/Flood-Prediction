import { useEffect, useMemo, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

function downloadCsv(filename, rows) {
  if (!rows.length) return;
  const escapeCell = (value) => {
    const text = String(value ?? "");
    const safeText = /^[=+\-@]/.test(text) ? `'${text}` : text;
    return `"${safeText.replaceAll('"', '""')}"`;
  };
  const csv = rows.map((row) => row.map(escapeCell).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export default function HistoricalFloodAnalysis() {
  const riskAssessments = useApi(api.monitoringRiskAssessments);
  const [records, setRecords] = useState([]);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [rainStartDate, setRainStartDate] = useState("");
  const [rainEndDate, setRainEndDate] = useState("");
  const [rainfall, setRainfall] = useState([]);
  const [rainfallSource, setRainfallSource] = useState("");
  const [rainfallError, setRainfallError] = useState("");
  const [rainfallLoading, setRainfallLoading] = useState(false);

  async function load(filters = {}) {
    setLoading(true);
    setError("");
    try {
      const response = await api.historicalFloods(filters);
      setRecords(response.events || []);
      setNote(response.note || "");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  const byYear = useMemo(() => {
    const counts = new Map();
    records.forEach((record) => {
      const year = record.event_date?.slice(0, 4);
      if (year) counts.set(year, (counts.get(year) || 0) + 1);
    });
    return [...counts.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([year, events]) => ({ year, events }));
  }, [records]);
  const byState = useMemo(() => {
    const counts = new Map();
    records.forEach((record) => {
      if (record.state) counts.set(record.state, (counts.get(record.state) || 0) + 1);
    });
    return [...counts.entries()].sort(([, a], [, b]) => b - a).map(([stateName, events]) => ({ state: stateName, events }));
  }, [records]);

  function applyFilters(event) {
    event.preventDefault();
    const filters = {};
    if (startDate) filters.start_date = startDate;
    if (endDate) filters.end_date = endDate;
    if (state.trim()) filters.state = state.trim();
    if (district.trim()) filters.district = district.trim();
    load(filters);
  }

  async function loadHistoricalRainfall(event) {
    event.preventDefault();
    setRainfall([]);
    setRainfallError("");
    setRainfallLoading(true);
    try {
      const response = await api.environmentHistorical(latitude, longitude, rainStartDate, rainEndDate);
      const daily = response.data?.daily || {};
      const values = (daily.time || []).map((date, index) => ({
        date,
        rainfall_mm: daily.precipitation_sum?.[index] ?? null,
      })).filter((record) => record.rainfall_mm !== null);
      setRainfall(values);
      setRainfallSource(response.source);
      if (!values.length) setRainfallError("The source returned no daily precipitation values for this query.");
    } catch (requestError) {
      setRainfallError(requestError.message);
    } finally {
      setRainfallLoading(false);
    }
  }

  const eventCsvRows = [
    ["event_date", "event_id", "state", "district", "latitude", "longitude", "label_source"],
    ...records.map((record) => [
      record.event_date, record.event_id, record.state, record.district,
      record.latitude, record.longitude, record.label_source,
    ]),
  ];
  const rainfallCsvRows = [
    ["date", "precipitation_mm_per_day", "source"],
    ...rainfall.map((record) => [record.date, record.rainfall_mm, rainfallSource]),
  ];
  const savedAssessments = riskAssessments.data?.risk_assessments || [];

  return (
    <div>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Source-attributed historical records</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Historical &amp; Reports</h1>
        <p className="mt-2 text-sm text-slate-600">Historical observations, provider rainfall reanalysis, and saved model assessments are kept distinct. Empty records are not treated as non-flood observations.</p>
      </header>

      <section className="rounded-lg bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="font-semibold text-navy">Historical flood-event records</h2>
            <p className="mt-1 text-sm text-slate-600">Source file: `data/processed/flood_events.csv` · only records with valid coordinates and source attribution are returned.</p>
          </div>
          <button type="button" disabled={!records.length} onClick={() => downloadCsv("verified-historical-flood-events.csv", eventCsvRows)} className="rounded border border-slate-300 px-3 py-2 text-sm disabled:opacity-40">Download event CSV</button>
        </div>
        <form onSubmit={applyFilters} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="text-sm">From<input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">To<input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">State / union territory<input value={state} onChange={(event) => setState(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">District<input value={district} onChange={(event) => setDistrict(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <button className="self-end rounded bg-aqua px-4 py-2 text-white">Filter records</button>
        </form>
        {loading && <p className="mt-4 text-slate-600">Loading historical event catalogue…</p>}
        {error && <p role="alert" className="mt-4 rounded bg-red-50 p-4 text-red-700">{error}</p>}
        {!loading && !error && !records.length && <p className="mt-4 rounded border border-amber-200 bg-amber-50 p-4 text-amber-900">{note || "No verified historical event records match these filters."}</p>}

        {records.length > 0 && (
          <>
            <div className="mt-5 grid gap-5 xl:grid-cols-2">
              <section className="rounded border p-4">
                <h3 className="font-medium text-navy">Records by year</h3>
                <div className="mt-3 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={byYear}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="year" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="events" name="Source records" fill="#0EA5A8" /></BarChart>
                  </ResponsiveContainer>
                </div>
              </section>
              {byState.length > 0 && (
                <section className="rounded border p-4">
                  <h3 className="font-medium text-navy">Records by state</h3>
                  <p className="mt-1 text-xs text-slate-500">Counts represent matching catalogue records, not complete state-level flood statistics.</p>
                  <div className="mt-3 h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={byState}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="state" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="events" name="Source records" fill="#102A43" /></BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>
              )}
            </div>
            <div className="mt-5 overflow-x-auto rounded border">
              <table className="w-full min-w-[700px] text-left text-sm">
                <thead className="bg-slate-100 text-slate-700"><tr>
                  <th className="p-3">Event date</th><th className="p-3">Event ID</th><th className="p-3">State / district</th>
                  <th className="p-3">Coordinates</th><th className="p-3">Source</th>
                </tr></thead>
                <tbody>{records.map((record, index) => <tr key={`${record.event_id}-${record.event_date}-${index}`} className="border-t">
                  <td className="p-3">{record.event_date}</td><td className="p-3">{record.event_id || "Not recorded"}</td>
                  <td className="p-3">{[record.state, record.district].filter(Boolean).join(" / ") || "Not recorded"}</td>
                  <td className="p-3">{record.latitude}, {record.longitude}</td><td className="p-3">{record.label_source}</td>
                </tr>)}</tbody>
              </table>
            </div>
          </>
        )}
      </section>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="font-semibold text-navy">Historical rainfall report</h2>
            <p className="mt-1 text-sm text-slate-600">Open-Meteo archive reanalysis for the requested coordinates and period; not direct ground-station observations.</p>
          </div>
          <button type="button" disabled={!rainfall.length} onClick={() => downloadCsv("historical-rainfall.csv", rainfallCsvRows)} className="rounded border border-slate-300 px-3 py-2 text-sm disabled:opacity-40">Download rainfall CSV</button>
        </div>
        <form onSubmit={loadHistoricalRainfall} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="text-sm">Latitude<input required type="number" step="any" min="-90" max="90" value={latitude} onChange={(event) => setLatitude(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">Longitude<input required type="number" step="any" min="-180" max="180" value={longitude} onChange={(event) => setLongitude(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">Start date<input required type="date" value={rainStartDate} onChange={(event) => setRainStartDate(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">End date<input required type="date" value={rainEndDate} onChange={(event) => setRainEndDate(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" /></label>
          <button disabled={rainfallLoading} className="self-end rounded bg-aqua px-4 py-2 text-white disabled:opacity-50">{rainfallLoading ? "Loading…" : "Load rainfall"}</button>
        </form>
        {rainfallError && <p role="alert" className="mt-3 text-sm text-amber-800">{rainfallError}</p>}
        {rainfall.length > 0 && (
          <>
            <p className="mt-3 text-xs text-slate-500">Source: {rainfallSource} · precipitation (mm/day) · {rainfall.length} returned records</p>
            <div className="mt-3 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={rainfall}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" /><YAxis unit=" mm" /><Tooltip /><Line type="monotone" dataKey="rainfall_mm" name="Precipitation (mm/day)" stroke="#0EA5A8" dot={false} /></LineChart>
              </ResponsiveContainer>
            </div>
          </>
        )}
      </section>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="font-semibold text-navy">Saved model risk assessments</h2>
            <p className="mt-1 text-sm text-slate-600">These records are stored only after the backend validates the model and inputs; they remain predictions, not historical flood observations.</p>
          </div>
          <button type="button" disabled={!savedAssessments.length} onClick={() => downloadCsv("saved-model-risk-assessments.csv", [
            ["location_id", "created_at", "model_version", "classification", "probability", "risk_category"],
            ...savedAssessments.map((item) => [item.location_id, item.created_at, item.model_version, item.classification, item.probability, item.risk_category]),
          ])} className="rounded border border-slate-300 px-3 py-2 text-sm disabled:opacity-40">Download assessments CSV</button>
        </div>
        {riskAssessments.error && <p role="alert" className="mt-3 text-sm text-red-700">{riskAssessments.error}</p>}
        {!riskAssessments.loading && !riskAssessments.error && !savedAssessments.length && <p className="mt-3 rounded bg-slate-50 p-4 text-sm text-slate-600">No validated model assessments are stored. No past risk values are fabricated.</p>}
        {savedAssessments.length > 0 && (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[600px] text-left text-sm">
              <thead className="text-xs uppercase text-slate-500"><tr><th className="py-2">Date</th><th>Location ID</th><th>Model</th><th>Classification</th><th>Probability</th><th>Recorded category</th></tr></thead>
              <tbody>{savedAssessments.map((item) => <tr key={item.id} className="border-t">
                <td className="py-2">{item.created_at}</td><td>{item.location_id}</td><td>{item.model_version}</td>
                <td>{item.classification === 1 ? "Flood class" : "Non-flood class"}</td><td>{(item.probability * 100).toFixed(1)}%</td><td>{item.risk_category}</td>
              </tr>)}</tbody>
            </table>
          </div>
        )}
      </section>
      <p className="mt-4 text-xs text-slate-500">Event records and risk assessments come from different sources and are not interchangeable. Missing records do not indicate non-flood conditions.</p>
    </div>
  );
}
