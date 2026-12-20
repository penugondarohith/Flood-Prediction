import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";

export default function HistoricalFloodAnalysis() {
  const [records, setRecords] = useState([]);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");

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
    return [...counts.entries()].sort(([, a], [, b]) => b - a).map(([state, events]) => ({ state, events }));
  }, [records]);

  function applyFilters(event) {
    event.preventDefault();
    const filters = {};
    if (startDate) filters.start_date = startDate;
    if (endDate) filters.end_date = endDate;
    load(filters);
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-navy">Historical Flood Analysis</h1>
      <p className="mt-2 text-sm text-slate-600">Historical records are observations, not model predictions. Counts are based only on the processed event catalogue.</p>
      <form onSubmit={applyFilters} className="mt-5 flex flex-wrap items-end gap-3 rounded-lg bg-white p-4 shadow-sm">
        <label className="text-sm">Event date from<input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} className="mt-1 block rounded border px-3 py-2" /></label>
        <label className="text-sm">Event date to<input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} className="mt-1 block rounded border px-3 py-2" /></label>
        <button className="rounded bg-aqua px-4 py-2 text-white">Filter records</button>
      </form>
      {loading && <p className="mt-4 text-slate-600">Loading historical event catalogue...</p>}
      {error && <p role="alert" className="mt-4 rounded bg-red-50 p-4 text-red-700">{error}</p>}
      {!loading && !error && records.length === 0 && (
        <p className="mt-4 rounded border border-amber-200 bg-amber-50 p-4 text-amber-900">
          {note || "No verified historical event records are available. State statistics and event trends are not calculated."}
        </p>
      )}

      {records.length > 0 && (
        <>
          <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
            <h2 className="font-semibold text-navy">Available event records by year</h2>
            <div className="mt-3 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={byYear}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="year" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="events" name="Source records" fill="#0EA5A8" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
          {byState.length > 0 && (
            <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
              <h2 className="font-semibold text-navy">Source records by state</h2>
              <p className="mt-1 text-xs text-slate-500">Counts represent records with a state value, not complete state-level flood statistics.</p>
              <div className="mt-3 h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={byState}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="state" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="events" name="Source records" fill="#102A43" /></BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          )}
          <div className="mt-5 overflow-x-auto rounded-lg bg-white shadow-sm">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-100 text-slate-700"><tr>
                <th className="p-3">Event date</th><th className="p-3">Event ID</th><th className="p-3">State</th>
                <th className="p-3">Coordinates</th><th className="p-3">Source</th>
              </tr></thead>
              <tbody>{records.map((record, index) => <tr key={`${record.event_id}-${record.event_date}-${index}`} className="border-t">
                <td className="p-3">{record.event_date}</td><td className="p-3">{record.event_id || "Not recorded"}</td>
                <td className="p-3">{record.state || "Not recorded"}</td>
                <td className="p-3">{record.latitude}, {record.longitude}</td><td className="p-3">{record.label_source}</td>
              </tr>)}</tbody>
            </table>
          </div>
        </>
      )}
      <p className="mt-3 text-xs text-slate-500">No event extent is treated as confirmed outside its documented observation. No event catalogue is currently present.</p>
    </div>
  );
}
