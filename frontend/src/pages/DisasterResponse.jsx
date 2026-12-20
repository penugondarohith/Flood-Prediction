import { useMemo } from "react";
import { api } from "../services/api";
import { useApi } from "../hooks/useApi";

const guidance = [
  {
    title: "Before flooding",
    points: [
      "Follow alerts and instructions from local authorities and official disaster-management channels.",
      "Keep medicines, drinking water, essential documents, a charged phone, and emergency supplies ready.",
      "Plan a safe route to higher ground and identify the nearest locally designated shelter.",
    ],
  },
  {
    title: "During flooding",
    points: [
      "Move away from rising water and follow evacuation instructions; do not walk, swim, or drive through floodwater.",
      "Keep away from downed power lines, damaged structures, and fast-moving water.",
      "Call emergency services if you or someone nearby is in immediate danger.",
    ],
  },
  {
    title: "After flooding",
    points: [
      "Return only when authorities say it is safe; avoid unstable buildings and contaminated water.",
      "Do not touch electrical equipment that is wet or standing in water; seek qualified help.",
      "Report urgent hazards to local authorities and follow official health and recovery guidance.",
    ],
  },
];

export default function DisasterResponse() {
  const assessments = useApi(api.monitoringRiskAssessments);
  const locations = useApi(api.monitoringLocations);
  const locationNames = useMemo(
    () => new Map((locations.data?.locations || []).map((location) => [location.id, location.name])),
    [locations.data],
  );
  const verifiedAssessments = (assessments.data?.risk_assessments || []).filter((item) =>
    ["high", "moderate", "low"].includes(String(item.risk_category || "").trim().toLowerCase()));

  return (
    <div>
      <header className="mb-6">
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Preparedness and official assistance</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Disaster Response</h1>
        <p className="mt-2 text-sm text-slate-600">
          This page provides general preparedness guidance, not an emergency dispatch or official warning service.
          Always follow local administration and emergency-management instructions.
        </p>
      </header>

      <section className="rounded-lg border border-red-300 bg-red-50 p-5">
        <p className="text-sm font-semibold uppercase tracking-wide text-red-800">Immediate emergency in India?</p>
        <p className="mt-2 text-2xl font-bold text-red-900">Call 112</p>
        <p className="mt-1 text-sm text-red-900">
          India Emergency Response Support System. Use the official <a className="underline" href="https://112.gov.in/" target="_blank" rel="noreferrer">112.gov.in</a> portal.
        </p>
      </section>

      <section className="mt-5 rounded-lg border border-amber-300 bg-amber-50 p-5">
        <h2 className="font-semibold text-amber-950">Area-specific risk status</h2>
        {assessments.error && <p role="alert" className="mt-2 text-sm text-red-700">{assessments.error}</p>}
        {assessments.loading && <p className="mt-2 text-sm text-amber-900">Checking saved model assessments…</p>}
        {!assessments.loading && !assessments.error && verifiedAssessments.length === 0 && (
          <p className="mt-2 text-sm text-amber-900">
            No saved, validated high/moderate/low risk assessments are available. This does not mean an area is safe or unaffected.
            Check official local warnings and evacuation instructions.
          </p>
        )}
        {verifiedAssessments.length > 0 && (
          <ul className="mt-3 space-y-2 text-sm text-slate-800">
            {verifiedAssessments.map((item) => (
              <li key={item.id} className="rounded bg-white p-3">
                <strong className="capitalize">{item.risk_category} risk</strong> · {locationNames.get(item.location_id) || `Monitoring location ${item.location_id}`}
                <span className="block text-xs text-slate-500">Model {item.model_version} · assessed {item.created_at}</span>
              </li>
            ))}
          </ul>
        )}
        {locations.error && <p className="mt-2 text-xs text-red-700">Monitoring location names unavailable: {locations.error}</p>}
      </section>

      <div className="mt-5 grid gap-5 lg:grid-cols-3">
        {guidance.map(({ title, points }) => (
          <section key={title} className="rounded-lg bg-white p-5 shadow-sm">
            <h2 className="font-semibold text-navy">{title}</h2>
            <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
              {points.map((point) => <li key={point}>{point}</li>)}
            </ul>
          </section>
        ))}
      </div>

      <section className="mt-5 rounded-lg bg-white p-5 shadow-sm">
        <h2 className="font-semibold text-navy">Official information</h2>
        <ul className="mt-3 space-y-2 text-sm">
          <li><a className="text-aqua underline" href="https://112.gov.in/" target="_blank" rel="noreferrer">Emergency Response Support System (112)</a></li>
          <li><a className="text-aqua underline" href="https://ndma.gov.in/" target="_blank" rel="noreferrer">National Disaster Management Authority (NDMA)</a></li>
        </ul>
        <p className="mt-3 text-xs text-slate-500">Contact numbers beyond the national ERSS portal are not listed unless verified for the relevant state or district.</p>
      </section>
    </div>
  );
}
