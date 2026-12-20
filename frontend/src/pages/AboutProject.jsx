import { api } from "../services/api";
import { useApi } from "../hooks/useApi";
import PageState from "../components/PageState";

export default function AboutProject() {
  const { data, loading, error } = useApi(api.projectInfo);
  const project = data || { technologyStack: {} };
  return (
    <PageState loading={loading} error={error}>
      <h1 className="text-2xl font-bold text-navy">About Project</h1>
      <p className="mt-3 max-w-3xl text-slate-700">
        This project establishes an open, production-oriented foundation for satellite-based flood detection,
        machine-learning prediction, and geospatial susceptibility mapping across India.
      </p>
      <section className="mt-6 rounded-lg bg-white p-5 shadow-sm">
        <h2 className="font-semibold text-navy">Technology Stack</h2>
        {Object.entries(project.technologyStack).map(([area, tools]) => (
          <p key={area} className="mt-3 text-sm text-slate-700">
            <strong className="capitalize">{area}: </strong>{tools.join(", ")}
          </p>
        ))}
      </section>
    </PageState>
  );
}
