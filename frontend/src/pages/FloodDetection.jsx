import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

export default function FloodDetection() {
  const { data, loading, error } = useApi(api.floodModelStatus);
  if (loading) return <p className="rounded bg-white p-5">Checking current detection requirements...</p>;
  if (error) return <p role="alert" className="rounded bg-red-50 p-5 text-red-700">{error}</p>;
  const status = data.current_flood;
  return (
    <div>
      <h1 className="text-2xl font-bold text-navy">Current Flood Detection</h1>
      <p className="mt-2 text-slate-600">Rainfall alone does not confirm inundation. Detection requires recent satellite observations and verified flood labels.</p>
      <section className="mt-5 rounded-lg border border-amber-300 bg-amber-50 p-5">
        <h2 className="font-semibold text-amber-950">{status.available ? "Verified model is available" : "Current flood detection unavailable"}</h2>
        <p className="mt-2 text-sm text-amber-900">No current observation is classified as flooded unless supported by a validated model and verified satellite observations.</p>
        {!status.available && <ul className="mt-3 list-disc pl-5 text-sm text-amber-900">{status.missing_requirements.map((item) => <li key={item}>{item}</li>)}</ul>}
      </section>
    </div>
  );
}
