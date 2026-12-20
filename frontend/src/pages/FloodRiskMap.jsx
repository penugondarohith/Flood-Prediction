import { useEffect, useMemo, useState } from "react";
import { CircleMarker, MapContainer, Marker, Popup, TileLayer } from "react-leaflet";
import { api } from "../services/api";

const RISK_COLORS = {
  high: "#dc2626",
  moderate: "#f97316",
  low: "#16a34a",
  unknown: "#9ca3af",
};

function normalizedRiskTier(value) {
  const category = String(value || "").trim().toLowerCase();
  if (category === "high" || category === "high risk") return "high";
  if (category === "moderate" || category === "moderate risk") return "moderate";
  if (category === "low" || category === "low risk") return "low";
  return "unknown";
}

function matchesSearch(record, query) {
  if (!query) return true;
  return [record.name, record.state, record.district, record.event_id]
    .some((value) => String(value || "").toLowerCase().includes(query));
}

export default function FloodRiskMap() {
  const [events, setEvents] = useState([]);
  const [locations, setLocations] = useState([]);
  const [assessments, setAssessments] = useState([]);
  const [stateFilter, setStateFilter] = useState("");
  const [districtFilter, setDistrictFilter] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [locationsError, setLocationsError] = useState("");
  const [riskError, setRiskError] = useState("");
  const [note, setNote] = useState("");

  async function loadEvents(filters = {}) {
    setLoading(true);
    setError("");
    try {
      const result = await api.historicalFloods(filters);
      setEvents(result.events || []);
      setNote(result.note || "");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadEvents();
    api.monitoringLocations()
      .then((result) => setLocations(result.locations || []))
      .catch((requestError) => setLocationsError(requestError.message));
    api.monitoringRiskAssessments()
      .then((result) => setAssessments(result.risk_assessments || []))
      .catch((requestError) => setRiskError(requestError.message));
  }, []);

  const assessmentByLocation = useMemo(() => {
    const result = new Map();
    for (const assessment of assessments) {
      if (!result.has(assessment.location_id)) result.set(assessment.location_id, assessment);
    }
    return result;
  }, [assessments]);
  const states = useMemo(() => [...new Set([
    ...events.map((record) => record.state),
    ...locations.map((record) => record.state),
  ].filter(Boolean))].sort(), [events, locations]);
  const districts = useMemo(() => [...new Set([
    ...events.map((record) => record.district),
    ...locations.map((record) => record.district),
  ].filter(Boolean))].sort(), [events, locations]);

  const query = search.trim().toLowerCase();
  const selectedEvents = events.filter((record) =>
    matchesSearch(record, query)
    && (!stateFilter || record.state === stateFilter)
    && (!districtFilter || record.district === districtFilter));
  const selectedLocations = locations.filter((location) => {
    const assessment = assessmentByLocation.get(location.id);
    const tier = normalizedRiskTier(assessment?.risk_category);
    return matchesSearch(location, query)
      && (!stateFilter || location.state === stateFilter)
      && (!districtFilter || location.district === districtFilter)
      && (riskFilter === "all" || tier === riskFilter);
  });

  function applyFilters(event) {
    event.preventDefault();
    const filters = {};
    if (stateFilter) filters.state = stateFilter;
    if (districtFilter) filters.district = districtFilter;
    if (startDate) filters.start_date = startDate;
    if (endDate) filters.end_date = endDate;
    loadEvents(filters);
  }

  return (
    <div>
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Verified locations and model-gated risk</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Flood Risk Map</h1>
        <p className="mt-2 text-sm text-slate-600">
          The map shows source-attributed historical events and saved monitored locations. Risk colors are used only when a stored, validated model assessment provides a supported risk tier.
        </p>
      </header>

      <form onSubmit={applyFilters} className="mt-5 grid gap-3 rounded-lg bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <label className="text-sm">Search locations
          <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, event, state, or district" className="mt-1 block w-full rounded border px-3 py-2" />
        </label>
        <label className="text-sm">State / union territory
          <select value={stateFilter} onChange={(event) => setStateFilter(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2">
            <option value="">All available states</option>
            {states.map((state) => <option key={state} value={state}>{state}</option>)}
          </select>
        </label>
        <label className="text-sm">District
          <select value={districtFilter} onChange={(event) => setDistrictFilter(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2">
            <option value="">All available districts</option>
            {districts.map((district) => <option key={district} value={district}>{district}</option>)}
          </select>
        </label>
        <label className="text-sm">Risk category
          <select value={riskFilter} onChange={(event) => setRiskFilter(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2">
            <option value="all">All categories</option>
            <option value="high">High</option>
            <option value="moderate">Moderate</option>
            <option value="low">Low</option>
            <option value="unknown">Unknown / insufficient data</option>
          </select>
        </label>
        <label className="text-sm">Historical event from
          <input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" />
        </label>
        <label className="text-sm">Historical event to
          <input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" />
        </label>
        <button className="self-end rounded bg-aqua px-4 py-2 text-white sm:col-span-2 lg:col-span-2">Apply filters</button>
      </form>

      <div className="mt-4 flex flex-wrap gap-3 rounded-lg bg-white p-4 text-xs text-slate-700 shadow-sm" aria-label="Map legend">
        {[
          ["high", "High risk"],
          ["moderate", "Moderate risk"],
          ["low", "Low risk"],
          ["unknown", "Unknown / insufficient data"],
        ].map(([tier, label]) => (
          <span key={tier} className="inline-flex items-center gap-2">
            <span className="h-3 w-3 rounded-full" style={{ backgroundColor: RISK_COLORS[tier] }} />
            {label}
          </span>
        ))}
        <span className="inline-flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-blue-800" />Historical event</span>
      </div>

      {loading && <p className="mt-4 text-slate-600">Loading verified locations…</p>}
      {error && <p role="alert" className="mt-4 rounded bg-red-50 p-4 text-red-700">{error}</p>}
      {locationsError && <p role="alert" className="mt-2 rounded bg-amber-50 p-3 text-sm text-amber-900">Monitoring locations unavailable: {locationsError}</p>}
      {riskError && <p role="alert" className="mt-2 rounded bg-amber-50 p-3 text-sm text-amber-900">Saved model assessments unavailable: {riskError}</p>}
      {!loading && !error && !selectedEvents.length && !selectedLocations.length && (
        <p className="mt-4 rounded border border-amber-200 bg-amber-50 p-4 text-amber-900">
          {note || "No verified locations match these filters. No risk zones are inferred from missing data."}
        </p>
      )}

      <div className="mt-5 h-[560px] overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
        <MapContainer center={[22.5937, 78.9629]} zoom={5} scrollWheelZoom className="h-full w-full">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {riskFilter === "all" && selectedEvents.map((record, index) => (
            <Marker key={`event-${record.event_id}-${record.event_date}-${index}`} position={[record.latitude, record.longitude]}>
              <Popup>
                <strong>Historical flood observation</strong>
                <br />Date: {record.event_date}
                <br />State / district: {[record.state, record.district].filter(Boolean).join(" / ") || "Not recorded"}
                <br />Source: {record.label_source}
                <br />Historical observation only; not a current risk classification.
              </Popup>
            </Marker>
          ))}
          {selectedLocations.map((location) => {
            const assessment = assessmentByLocation.get(location.id);
            const tier = normalizedRiskTier(assessment?.risk_category);
            return (
              <CircleMarker
                key={`location-${location.id}`}
                center={[location.latitude, location.longitude]}
                radius={8}
                pathOptions={{ color: RISK_COLORS[tier], fillColor: RISK_COLORS[tier], fillOpacity: 0.8 }}
              >
                <Popup>
                  <strong>{location.name}</strong>
                  <br />Monitored location · {[location.state, location.district].filter(Boolean).join(" / ") || "Administrative area not recorded"}
                  <br />Risk: {assessment ? assessment.risk_category : "Unknown / insufficient data"}
                  {assessment && <><br />Model: {assessment.model_version}<br />Assessed: {assessment.created_at}</>}
                  {!assessment && <><br />No saved model assessment; this marker does not indicate flood risk.</>}
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>
      <p className="mt-2 text-xs text-slate-500">
        Visible records: {riskFilter === "all" ? selectedEvents.length : 0} historical events and {selectedLocations.length} monitored locations.
        Administrative boundary polygons are not displayed unless verified boundary data is available.
      </p>
    </div>
  );
}
