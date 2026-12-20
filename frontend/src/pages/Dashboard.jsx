import { Link } from "react-router-dom";
import PageState from "../components/PageState";
import StatusCard from "../components/StatusCard";
import { useApi } from "../hooks/useApi";
import { NAVIGATION_ITEMS } from "../navigation";
import { api } from "../services/api";

function latestRiskAssessments(records = []) {
  const latestByLocation = new Map();
  for (const record of records) {
    if (!latestByLocation.has(record.location_id)) {
      latestByLocation.set(record.location_id, record);
    }
  }
  return [...latestByLocation.values()];
}

function riskTierCounts(records) {
  return records.reduce((counts, record) => {
    const category = String(record.risk_category || "").trim().toLowerCase();
    if (category === "high" || category === "high risk") counts.high += 1;
    if (category === "moderate" || category === "moderate risk") counts.moderate += 1;
    if (category === "low" || category === "low risk") counts.low += 1;
    return counts;
  }, { high: 0, moderate: 0, low: 0 });
}

export default function Dashboard() {
  const overview = useApi(api.dashboardOverview);
  const monitoring = useApi(api.monitoringStatus);
  const locations = useApi(api.monitoringLocations);
  const alerts = useApi(api.monitoringAlerts);
  const riskAssessments = useApi(api.monitoringRiskAssessments);
  const data = overview.data;
  const modelAvailable = data?.model_status?.available === true;
  const recentAssessments = latestRiskAssessments(riskAssessments.data?.risk_assessments);
  const riskCounts = riskTierCounts(recentAssessments);
  const hasRiskTiers = modelAvailable && recentAssessments.some((record) =>
    ["high", "high risk", "moderate", "moderate risk", "low", "low risk"]
      .includes(String(record.risk_category || "").trim().toLowerCase()));
  const latestObservations = (locations.data?.locations || [])
    .flatMap((location) => (location.latest_measurements || []).map((record) => ({
      ...record,
      location_name: location.name,
    })))
    .sort((a, b) => String(b.observation_timestamp).localeCompare(String(a.observation_timestamp)))
    .slice(0, 5);
  const activeAlerts = (alerts.data?.alerts || []).slice(0, 5);

  return (
    <PageState loading={overview.loading} error={overview.error}>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">India-wide flood intelligence</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Environmental Flood Detection &amp; Geospatial Prediction</h1>
        <p className="mt-2 text-slate-600">
          Flood-risk classifications and predictions are shown only when supported by verified model outputs and data.
          Current dataset and model limitations are reported transparently.
        </p>
      </header>

      <section aria-label="Flood situation summary" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatusCard
          title="Monitored locations"
          value={monitoring.data?.status?.active_locations ?? (monitoring.loading ? "…" : "Unavailable")}
          detail="Active locations in the monitoring registry"
        />
        <StatusCard
          title="Historical flood events"
          value={data?.historical_flood_events ?? "Unavailable"}
          detail={data?.historical_events_note || "Source-attributed historical records"}
        />
        <StatusCard
          title="Current risk classifications"
          value={modelAvailable ? recentAssessments.length : "Unavailable"}
          detail={modelAvailable ? "Latest saved assessment per location" : "Verified model requirements are not met"}
          tone={modelAvailable ? "green" : "amber"}
        />
        <StatusCard
          title="High-risk areas"
          value={hasRiskTiers ? riskCounts.high : "Unavailable"}
          detail={hasRiskTiers ? "Validated model-provided tier" : "No validated risk-tier results are available"}
          tone={hasRiskTiers ? "green" : "amber"}
        />
        <StatusCard
          title="Moderate-risk areas"
          value={hasRiskTiers ? riskCounts.moderate : "Unavailable"}
          detail={hasRiskTiers ? "Validated model-provided tier" : "No validated risk-tier results are available"}
          tone={hasRiskTiers ? "green" : "amber"}
        />
        <StatusCard
          title="Low-risk areas"
          value={hasRiskTiers ? riskCounts.low : "Unavailable"}
          detail={hasRiskTiers ? "Validated model-provided tier" : "No validated risk-tier results are available"}
          tone={hasRiskTiers ? "green" : "amber"}
        />
      </section>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <section className="rounded-lg bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-semibold text-navy">Latest environmental monitoring</h2>
            <Link to="/monitoring" className="text-sm text-aqua underline">Open monitoring</Link>
          </div>
          {locations.error && <p role="alert" className="mt-3 text-sm text-red-700">{locations.error}</p>}
          {locations.loading && <p className="mt-3 text-sm text-slate-500">Loading monitoring records…</p>}
          {!locations.loading && !locations.error && !latestObservations.length && (
            <p className="mt-3 rounded bg-slate-50 p-4 text-sm text-slate-600">
              No environmental history is stored yet. Add a monitoring location and refresh it to collect available provider data.
            </p>
          )}
          {latestObservations.length > 0 && (
            <div className="mt-3 overflow-x-auto">
              <table className="w-full min-w-[540px] text-left text-sm">
                <thead className="text-xs uppercase text-slate-500"><tr><th className="py-2">Location</th><th>Measurement</th><th>Value</th><th>Time / data kind</th></tr></thead>
                <tbody>
                  {latestObservations.map((record, index) => (
                    <tr key={`${record.location_id}-${record.variable_name}-${record.observation_timestamp}-${index}`} className="border-t">
                      <td className="py-2">{record.location_name}</td>
                      <td>{record.variable_name}</td>
                      <td>{record.value} {record.unit || ""}</td>
                      <td>{record.observation_timestamp}<span className="block text-xs text-slate-500">{record.data_kind} · {record.source_id}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="mt-3 text-xs text-slate-500">Provider estimates and forecasts are labelled as such; they are not necessarily direct station observations.</p>
        </section>

        <section className="rounded-lg bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-semibold text-navy">Recent advisory alerts</h2>
            <Link to="/monitoring" className="text-sm text-aqua underline">Review alerts</Link>
          </div>
          {alerts.error && <p role="alert" className="mt-3 text-sm text-red-700">{alerts.error}</p>}
          {alerts.loading && <p className="mt-3 text-sm text-slate-500">Loading alerts…</p>}
          {!alerts.loading && !alerts.error && !activeAlerts.length && (
            <p className="mt-3 rounded bg-slate-50 p-4 text-sm text-slate-600">No active monitoring alerts are recorded.</p>
          )}
          <div className="mt-3 space-y-3">
            {activeAlerts.map((alert) => (
              <article key={alert.id} className="rounded border border-amber-200 bg-amber-50 p-3">
                <p className="text-xs font-semibold uppercase text-amber-900">{alert.severity} · {alert.alert_category.replaceAll("_", " ")}</p>
                <p className="mt-1 text-sm font-medium text-slate-900">{alert.location_name || "System-wide provider"}</p>
                <p className="mt-1 text-sm text-slate-700">{alert.explanation}</p>
                <p className="mt-2 text-xs text-slate-500">{alert.created_at} · {alert.source_id || "Local availability check"}</p>
              </article>
            ))}
          </div>
          <p className="mt-3 text-xs text-slate-500">Advisory monitoring signals are not official emergency warnings or model-generated flood-risk classifications.</p>
        </section>
      </div>

      <section className="mt-6">
        <h2 className="font-semibold text-navy">Quick access</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {NAVIGATION_ITEMS.filter(({ path }) => path !== "/").map(({ label, path }) => (
            <Link key={path} to={path} className="rounded-lg border border-slate-200 bg-white p-4 font-medium text-navy shadow-sm hover:border-aqua">
              {label}<span aria-hidden="true" className="float-right text-aqua">→</span>
            </Link>
          ))}
        </div>
      </section>
    </PageState>
  );
}
