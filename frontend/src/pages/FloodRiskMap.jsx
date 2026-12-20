import { useEffect, useMemo, useState } from "react";
import { CircleMarker, MapContainer, Marker, Popup, TileLayer } from "react-leaflet";
import { api } from "../services/api";

export default function FloodRiskMap() {
  const [records, setRecords] = useState([]);
  const [stateFilter, setStateFilter] = useState("");
  const [stateInput, setStateInput] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [monitoringLocations, setMonitoringLocations] = useState([]);
  const [monitoringError, setMonitoringError] = useState("");

  async function loadLocations(filters = {}) {
    setLoading(true);
    setError("");
    try {
      const result = await api.floodLocations(filters);
      setRecords(result.locations || []);
      setNote(result.note || "");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadLocations();
    api.monitoringLocations()
      .then((result) => setMonitoringLocations(result.locations || []))
      .catch((requestError) => setMonitoringError(requestError.message));
  }, []);

  const states = useMemo(
    () => [...new Set(records.map((record) => record.state).filter(Boolean))].sort(),
    [records],
  );

  function applyFilters(event) {
    event.preventDefault();
    const filters = {};
    if (stateInput) filters.state = stateInput;
    if (startDate) filters.start_date = startDate;
    if (endDate) filters.end_date = endDate;
    setStateFilter(stateInput);
    loadLocations(filters);
  }

  const visibleRecords = stateFilter
    ? records.filter((record) => record.state === stateFilter)
    : records;
  const visibleMonitoringLocations = stateFilter
    ? monitoringLocations.filter((location) => location.state === stateFilter)
    : monitoringLocations;

  return (
    <div>
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Verified event locations</p>
        <h1 className="mt-1 text-2xl font-bold text-navy">Interactive India Flood Map</h1>
        <p className="mt-2 text-sm text-slate-600">Markers are shown only for records with an event date, coordinates, and source in the processed historical event file. No risk surface is inferred.</p>
      </header>
      <form onSubmit={applyFilters} className="mt-5 flex flex-wrap items-end gap-3 rounded-lg bg-white p-4 shadow-sm">
        <label className="text-sm">State
          <select value={stateInput} onChange={(event) => setStateInput(event.target.value)} className="mt-1 block rounded border px-3 py-2">
            <option value="">All available states</option>
            {states.map((state) => <option key={state} value={state}>{state}</option>)}
          </select>
        </label>
        <label className="text-sm">From
          <input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} className="mt-1 block rounded border px-3 py-2" />
        </label>
        <label className="text-sm">To
          <input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} className="mt-1 block rounded border px-3 py-2" />
        </label>
        <label className="text-sm">Risk category
          <select disabled className="mt-1 block rounded border bg-slate-100 px-3 py-2"><option>Unavailable — no validated model</option></select>
        </label>
        <button className="rounded bg-aqua px-4 py-2 text-white">Apply filters</button>
      </form>

      {loading && <p className="mt-4 text-slate-600">Loading verified locations...</p>}
      {error && <p role="alert" className="mt-4 rounded bg-red-50 p-4 text-red-700">{error}</p>}
      {!loading && !error && !visibleRecords.length && (
        <p className="mt-4 rounded border border-amber-200 bg-amber-50 p-4 text-amber-900">
          {note || "No verified historical flood locations are available for these filters. No event markers are displayed."}
        </p>
      )}

      <div className="mt-5 h-[560px] overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
        <MapContainer center={[22.5937, 78.9629]} zoom={5} scrollWheelZoom className="h-full w-full">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {visibleRecords.map((record, index) => (
            <Marker key={`${record.event_id}-${record.event_date}-${index}`} position={[record.latitude, record.longitude]}>
              <Popup>
                <strong>Historical flood observation</strong>
                <br />Date: {record.event_date}
                <br />State: {record.state || "Not recorded"}
                <br />Source: {record.label_source}
                {record.event_id && <><br />Event: {record.event_id}</>}
              </Popup>
            </Marker>
          ))}
          {visibleMonitoringLocations.map((location) => (
            <CircleMarker
              key={`monitoring-${location.id}`}
              center={[location.latitude, location.longitude]}
              radius={7}
              pathOptions={{ color: "#0f766e", fillColor: "#2dd4bf", fillOpacity: 0.85 }}
            >
              <Popup>
                <strong>Monitored location</strong>
                <br />{location.name}
                <br />{location.state || "State not recorded"}
                <br />Monitoring point only; not a flood event or risk classification.
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>
      <p className="mt-2 text-xs text-slate-500">Displayed event markers: {visibleRecords.length}. OpenStreetMap provides the base map only.</p>
      <p className="mt-1 text-xs text-teal-800">Teal circles: {visibleMonitoringLocations.length} active monitoring locations; they do not represent flood events or risk.</p>
      {monitoringError && <p className="mt-1 text-xs text-amber-800">Monitoring-location overlay unavailable: {monitoringError}</p>}
    </div>
  );
}
