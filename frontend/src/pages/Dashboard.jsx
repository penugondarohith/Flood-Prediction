import { api } from "../services/api";
import { useApi } from "../hooks/useApi";
import PageState from "../components/PageState";
import StatusCard from "../components/StatusCard";

export default function Dashboard() {
  const health = useApi(api.health);
  const project = useApi(api.projectInfo);
  const datasets = useApi(api.datasets);
  const status = useApi(api.systemStatus);
  const training = useApi(api.trainingSummary);

  const loading = health.loading || project.loading || datasets.loading || status.loading || training.loading;
  const error = health.error || project.error || datasets.error || status.error || training.error;

  return (
    <PageState loading={loading} error={error}>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Environmental Intelligence</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">{project.data.projectName}</h1>
        <p className="mt-2 text-slate-600">Geographical coverage: {project.data.coverage}</p>
      </header>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatusCard title="Backend" value={health.data.status} detail="Connected to Flask API" tone="green" />
        <StatusCard title="Current flood detection" value="Pending verified labels" detail="Satellite/environment integration is not trained" />
        <StatusCard title="Future flood prediction" value="Pending verified outcomes" detail="No model is claimed available" />
        <StatusCard title="Development phase" value={`Phase ${status.data.phase}`} detail={status.data.phaseName} tone="amber" />
        <StatusCard title="Dataset readiness" value={`${datasets.data.count} identified sources`} detail={`${training.data.verified_flood_labels || 0} verified flood and ${training.data.verified_non_flood_labels || 0} verified non-flood labels`} />
      </div>

      <section className="mt-6 grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Project Objectives</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
            {project.data.objectives.map((objective) => <li key={objective}>{objective}</li>)}
          </ul>
        </div>
        <div className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Planned Dataset Catalogue</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {datasets.data.datasets.map((dataset) => (
              <li key={dataset.dataset_id} className="flex justify-between border-b border-slate-100 pb-2">
                <span>{dataset.dataset_name}</span>
                <span className="font-medium capitalize text-amber-700">{dataset.download_status}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </PageState>
  );
}
