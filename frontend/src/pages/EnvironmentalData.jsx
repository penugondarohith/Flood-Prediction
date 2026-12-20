import { useMemo, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import PageState from "../components/PageState";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { Link } from "react-router-dom";

const categories = ["All", "Rainfall", "Elevation", "Satellite Imagery", "Land Cover", "River Network", "Historical Flood Data"];

export default function EnvironmentalData() {
  const { data, loading, error } = useApi(api.datasets);
  const inventory = data || { note: "", datasets: [] };
  const [category, setCategory] = useState("All");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [series, setSeries] = useState([]);
  const [seriesSource, setSeriesSource] = useState("");
  const [seriesError, setSeriesError] = useState("");
  const [seriesLoading, setSeriesLoading] = useState(false);

  const filtered = useMemo(
    () => data?.datasets?.filter((dataset) => category === "All" || dataset.category === category) || [],
    [data, category],
  );

  async function loadHistoricalWeather(event) {
    event.preventDefault();
    setSeries([]);
    setSeriesError("");
    setSeriesLoading(true);
    try {
      const response = await api.environmentHistorical(latitude, longitude, startDate, endDate);
      const daily = response.data?.daily || {};
      const values = (daily.time || []).map((time, index) => ({
        date: time,
        rainfall_mm: daily.precipitation_sum?.[index] ?? null,
      })).filter((record) => record.rainfall_mm !== null);
      setSeries(values);
      setSeriesSource(response.source);
      if (!values.length) setSeriesError("The source returned no daily precipitation values for this query.");
    } catch (requestError) {
      setSeriesError(requestError.message);
    } finally {
      setSeriesLoading(false);
    }
  }

  return (
    <PageState loading={loading} error={error}>
      <h1 className="text-2xl font-bold text-navy">Environmental Data</h1>
      <p className="mt-2 text-sm text-slate-600">{inventory.note}</p>
      <section className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-cyan-100 bg-cyan-50 p-4">
        <p className="text-sm text-slate-700">Persisted environmental measurements, per-location trends, source freshness, and collection history are available in monitoring.</p>
        <Link to="/monitoring" className="rounded bg-aqua px-4 py-2 text-sm text-white">Open monitoring history</Link>
      </section>
      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <h2 className="font-semibold text-navy">Historical rainfall series</h2>
        <p className="mt-1 text-sm text-slate-600">Open-Meteo archive reanalysis, not direct ground-station observations.</p>
        <form onSubmit={loadHistoricalWeather} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="text-sm">Latitude<input required type="number" step="any" min="-90" max="90" value={latitude} onChange={(event) => setLatitude(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">Longitude<input required type="number" step="any" min="-180" max="180" value={longitude} onChange={(event) => setLongitude(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">Start date<input required type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
          <label className="text-sm">End date<input required type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} className="mt-1 w-full rounded border px-3 py-2" /></label>
          <button disabled={seriesLoading} className="self-end rounded bg-aqua px-4 py-2 text-white disabled:opacity-50">{seriesLoading ? "Loading..." : "Load rainfall"}</button>
        </form>
        {seriesError && <p role="alert" className="mt-3 text-sm text-amber-800">{seriesError}</p>}
        {series.length > 0 && (
          <>
            <p className="mt-3 text-xs text-slate-500">Source: {seriesSource} · Precipitation (mm/day) · {series.length} returned daily records</p>
            <div className="mt-3 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={series}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" /><YAxis unit=" mm" /><Tooltip /><Line type="monotone" dataKey="rainfall_mm" name="Precipitation (mm/day)" stroke="#0EA5A8" dot={false} /></LineChart>
              </ResponsiveContainer>
            </div>
          </>
        )}
      </section>

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        {[
          ["Elevation distribution", "SRTM tiles are not locally available."],
          ["Slope distribution", "Slope requires verified elevation raster processing."],
          ["River-distance analysis", "No verified river network or distance layer is available."],
          ["Land-cover distribution", "No verified WorldCover raster is available."],
          ["Flood/non-flood comparison", "No verified binary label records are available."],
          ["Correlation heatmap", "Requires aligned, complete environmental and label observations."],
        ].map(([title, detail]) => (
          <section key={title} className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="font-semibold text-navy">{title}</h2>
            <p className="mt-2 text-sm text-slate-600">{detail}</p>
            <div className="mt-4 rounded bg-slate-50 p-4 text-sm text-slate-500">No verified data available to visualize.</div>
          </section>
        ))}
      </div>

      <div className="mt-6 flex flex-wrap gap-2">
        {categories.map((item) => <button key={item} type="button" onClick={() => setCategory(item)} className={`rounded-full px-3 py-1 text-sm ${category === item ? "bg-aqua text-white" : "border border-slate-300 bg-white text-slate-700"}`}>{item}</button>)}
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        {filtered.map((dataset) => (
          <article key={dataset.dataset_id} className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="font-semibold text-navy">{dataset.dataset_name}</h2>
            <p className="mt-1 text-xs font-medium uppercase tracking-wide text-slate-500">{dataset.source_organization} | {dataset.category}</p>
            <dl className="mt-3 space-y-1 text-sm text-slate-700">
              <div><dt className="inline font-medium">Download:</dt> <dd className="inline">{dataset.download_status}</dd></div>
              <div><dt className="inline font-medium">Verification:</dt> <dd className="inline">{dataset.verification_status}</dd></div>
              <div><dt className="inline font-medium">Coverage:</dt> <dd className="inline">{dataset.geographical_coverage}</dd></div>
              <div><dt className="inline font-medium">Spatial resolution:</dt> <dd className="inline">{dataset.spatial_resolution}</dd></div>
              <div><dt className="inline font-medium">Temporal coverage:</dt> <dd className="inline">{dataset.start_date} to {dataset.end_date}</dd></div>
            </dl>
            <a className="mt-3 inline-block text-sm font-medium text-aqua underline" href={dataset.official_source_url} target="_blank" rel="noreferrer">Official source</a>
          </article>
        ))}
      </div>
      {!filtered.length && <p className="mt-5 rounded border border-slate-200 bg-white p-5 text-slate-600">No inventory records match this category.</p>}
    </PageState>
  );
}
