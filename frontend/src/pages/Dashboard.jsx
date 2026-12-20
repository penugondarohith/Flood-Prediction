import { api } from "../services/api";
import { useApi } from "../hooks/useApi";
import PageState from "../components/PageState";
import StatusCard from "../components/StatusCard";
import { useState } from "react";
import { Link } from "react-router-dom";

export default function Dashboard() {
  const overview = useApi(api.dashboardOverview);
  const monitoring = useApi(api.monitoringStatus);
  const data = overview.data || {
    monitored_locations: 0,
    historical_flood_events: 0,
    current_risk_classifications: 0,
    high_risk_regions: [],
    dataset_sources_identified: 0,
    historical_events_note: "No verified historical flood-event records are available.",
    risk_note: "No current risk classifications are generated.",
    model_validation_status: "UNAVAILABLE",
    model_status: { available: false, prediction_message: "", missing_requirements: [] },
  };
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [environment, setEnvironment] = useState(null);
  const [environmentError, setEnvironmentError] = useState("");
  const [environmentLoading, setEnvironmentLoading] = useState(false);

  async function loadEnvironment(event) {
    event.preventDefault();
    setEnvironmentError("");
    setEnvironment(null);
    setEnvironmentLoading(true);
    try {
      const result = await api.environmentalData(latitude, longitude);
      setEnvironment(result);
    } catch (error) {
      setEnvironmentError(error.message);
    } finally {
      setEnvironmentLoading(false);
    }
  }

  return (
    <PageState loading={overview.loading} error={overview.error}>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">India Flood Intelligence</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Monitoring Overview</h1>
        <p className="mt-2 text-slate-600">
          {data.historical_data_available
            ? "Figures below are derived from locally available records."
            : "No verified historical events or validated training records are currently available."}
        </p>
      </header>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatusCard
          title="Active monitored locations"
          value={monitoring.error ? "Unavailable" : (monitoring.data?.status?.active_locations ?? (monitoring.loading ? "…" : 0))}
          detail="Persistent monitoring registry"
          tone={monitoring.error ? "amber" : "blue"}
        />
        <StatusCard title="Training locations" value={data.monitored_locations} detail="Unique locations in prepared observations" />
        <StatusCard title="Historical flood events" value={data.historical_flood_events} detail={data.historical_events_note || "Verified event records"} />
        <StatusCard title="Current risk classifications" value={data.current_risk_classifications} detail={data.risk_note} />
        <StatusCard title="High-risk regions" value={data.high_risk_regions.length} detail="No supported risk zones available" />
        <StatusCard title="Dataset sources" value={data.dataset_sources_identified} detail="Sources identified; not necessarily downloaded" />
        <StatusCard title="Model validation" value={data.model_validation_status} detail={data.model_status.missing_requirements[0] || "Verified model available"} tone={data.model_status.available ? "green" : "amber"} />
      </div>

      <section className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-cyan-100 bg-cyan-50 p-4">
        <div>
          <h2 className="font-semibold text-navy">Environmental monitoring</h2>
          <p className="mt-1 text-sm text-slate-600">
            {monitoring.error
              ? `Monitoring status unavailable: ${monitoring.error}`
              : `${monitoring.data?.status?.stale_location_count ?? 0} stale locations · scheduler ${monitoring.data?.scheduler?.enabled ? "enabled" : "disabled"}`}
          </p>
        </div>
        <Link to="/monitoring" className="rounded bg-aqua px-4 py-2 text-sm text-white">Manage monitoring</Link>
      </section>

      <section className="mt-6 grid gap-6 xl:grid-cols-2">
        <div className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Current Environmental Conditions</h2>
          <p className="mt-1 text-sm text-slate-600">Retrieve Open-Meteo weather-model estimates for a coordinate; these are not direct station observations.</p>
          <form onSubmit={loadEnvironment} className="mt-4 flex flex-wrap gap-2">
            <input aria-label="Latitude" type="number" step="any" min="-90" max="90" required value={latitude} onChange={(event) => setLatitude(event.target.value)} placeholder="Latitude" className="rounded border px-3 py-2" />
            <input aria-label="Longitude" type="number" step="any" min="-180" max="180" required value={longitude} onChange={(event) => setLongitude(event.target.value)} placeholder="Longitude" className="rounded border px-3 py-2" />
            <button disabled={environmentLoading} className="rounded bg-aqua px-4 py-2 text-white disabled:opacity-50">{environmentLoading ? "Loading..." : "Get conditions"}</button>
          </form>
          {environmentError && <p role="alert" className="mt-3 text-sm text-red-700">{environmentError}</p>}
          {environment && (
            <div className="mt-4 text-sm">
              <p className="font-medium">Available · {environment.source}</p>
              <pre className="mt-2 overflow-auto rounded bg-slate-50 p-3 text-xs">{JSON.stringify(environment.data.current || {}, null, 2)}</pre>
            </div>
          )}
          {!environment && !environmentError && <p className="mt-4 text-sm text-slate-500">No location-specific measurements requested.</p>}
        </div>
        <div className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Model and Data Status</h2>
          <p className="mt-2 text-sm text-slate-600">{data.model_status.prediction_message || "Prediction available."}</p>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-600">
            {data.model_status.missing_requirements.map((requirement) => <li key={requirement}>{requirement}</li>)}
          </ul>
        </div>
      </section>
    </PageState>
  );
}
