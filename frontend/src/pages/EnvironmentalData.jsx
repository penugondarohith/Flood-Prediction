import { api } from "../services/api";
import { useApi } from "../hooks/useApi";
import PageState from "../components/PageState";
import { useMemo, useState } from "react";

export default function EnvironmentalData() {
  const { data, loading, error } = useApi(api.datasets);
  const training = useApi(api.trainingSummary);
  const [category, setCategory] = useState("All");
  const categories = ["All", "Rainfall", "Elevation", "Satellite Imagery", "Land Cover", "River Network", "Historical Flood Data"];
  const filtered = useMemo(
    () => data?.datasets?.filter((dataset) => category === "All" || dataset.category === category) || [],
    [data, category],
  );

  return (
    <PageState loading={loading} error={error}>
      <h1 className="text-2xl font-bold text-navy">Environmental Data</h1>
      <p className="mt-2 text-sm text-slate-600">{data.note}</p>
      <section className="mt-5 grid gap-3 md:grid-cols-4">
        <div className="rounded bg-white p-4 shadow-sm"><strong>Training observations</strong><p>{training.data?.total_observations ?? 0}</p></div>
        <div className="rounded bg-white p-4 shadow-sm"><strong>Verified flood</strong><p>{training.data?.verified_flood_labels ?? 0}</p></div>
        <div className="rounded bg-white p-4 shadow-sm"><strong>Verified non-flood</strong><p>{training.data?.verified_non_flood_labels ?? 0}</p></div>
        <div className="rounded bg-white p-4 shadow-sm"><strong>Training status</strong><p>{training.data?.available ? "Available" : "Blocked"}</p></div>
      </section>
      <div className="mt-5 flex flex-wrap gap-2">
        {categories.map((item) => (
          <button
            type="button"
            key={item}
            onClick={() => setCategory(item)}
            className={`rounded-full px-3 py-1 text-sm ${category === item ? "bg-aqua text-white" : "border border-slate-300 bg-white text-slate-700"}`}
          >
            {item}
          </button>
        ))}
      </div>
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        {filtered.map((dataset) => (
          <article key={dataset.dataset_id} className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="font-semibold text-navy">{dataset.dataset_name}</h2>
            <p className="mt-1 text-xs font-medium uppercase tracking-wide text-slate-500">
              {dataset.source_organization} | {dataset.category}
            </p>
            <dl className="mt-3 space-y-1 text-sm text-slate-700">
              <div><dt className="inline font-medium">Download:</dt> <dd className="inline">{dataset.download_status}</dd></div>
              <div><dt className="inline font-medium">Verification:</dt> <dd className="inline">{dataset.verification_status}</dd></div>
              <div><dt className="inline font-medium">Coverage:</dt> <dd className="inline">{dataset.geographical_coverage}</dd></div>
              <div><dt className="inline font-medium">Spatial resolution:</dt> <dd className="inline">{dataset.spatial_resolution}</dd></div>
              <div><dt className="inline font-medium">Temporal coverage:</dt> <dd className="inline">{dataset.start_date} to {dataset.end_date}</dd></div>
            </dl>
            {dataset.official_source_url && (
              <a className="mt-3 inline-block text-sm font-medium text-aqua underline" href={dataset.official_source_url} target="_blank" rel="noreferrer">
                Official source
              </a>
            )}
          </article>
        ))}
      </div>
      {filtered.length === 0 && (
        <div className="mt-6 rounded-lg border border-slate-200 bg-white p-6 text-slate-600">
          No inventory records match this filter.
        </div>
      )}
    </PageState>
  );
}
