import { useState } from "react";
import LocationPicker from "../components/LocationPicker";
import PageState from "../components/PageState";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

const numericFields = [
  ["rainfall_mm", "Rainfall (mm/day)"],
  ["rainfall_previous_24h_mm", "Rainfall previous 24h (mm)"],
  ["rainfall_previous_72h_mm", "Rainfall previous 72h (mm)"],
  ["forecast_rainfall_next_24h_mm", "Forecast rainfall next 24h (mm)"],
  ["elevation_m", "Elevation (m)"],
  ["slope_degrees", "Slope (degrees)"],
  ["river_distance_m", "Distance from river (m)"],
  ["river_discharge_m3s", "River discharge (m3/s)"],
];

export default function FloodPrediction() {
  const modelStatus = useApi(api.floodModelStatus);
  const [values, setValues] = useState({
    latitude: "",
    longitude: "",
    rainfall_mm: "",
    rainfall_previous_24h_mm: "",
    rainfall_previous_72h_mm: "",
    forecast_rainfall_next_24h_mm: "",
    elevation_m: "",
    slope_degrees: "",
    river_distance_m: "",
    river_discharge_m3s: "",
    land_cover_class: "",
  });
  const [environment, setEnvironment] = useState(null);
  const [environmentError, setEnvironmentError] = useState("");
  const [prediction, setPrediction] = useState(null);
  const [predictionError, setPredictionError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [workflow, setWorkflow] = useState("current_flood");

  function setField(key, value) {
    setValues((current) => ({ ...current, [key]: value }));
  }

  function setLocation(location) {
    setValues((current) => ({
      ...current,
      latitude: String(location.latitude),
      longitude: String(location.longitude),
    }));
  }

  async function loadEnvironment() {
    setEnvironmentError("");
    setEnvironment(null);
    try {
      const result = await api.environmentalData(values.latitude, values.longitude);
      setEnvironment(result);
    } catch (error) {
      setEnvironmentError(error.message);
    }
  }

  async function submit(event) {
    event.preventDefault();
    setPrediction(null);
    setPredictionError("");
    setSubmitting(true);
    try {
      const response = workflow === "current_flood"
        ? await api.predictCurrent(values)
        : await api.predictFuture(values);
      setPrediction(response);
    } catch (error) {
      setPredictionError(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  const currentStatus = modelStatus.data?.current_flood;
  const futureStatus = modelStatus.data?.future_flood;
  const selectedStatus = workflow === "current_flood" ? currentStatus : futureStatus;
  const predictionAvailable = Boolean(selectedStatus?.available);

  return (
    <PageState loading={modelStatus.loading} error={modelStatus.error}>
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">Verified model inference</p>
        <h1 className="mt-1 text-2xl font-bold text-navy">Flood Prediction</h1>
        <p className="mt-2 text-sm text-slate-600">Manually supplied and service-retrieved inputs remain distinct. A model output is not a confirmed flood observation.</p>
      </header>

      <section className={`mt-5 rounded-lg border p-5 ${predictionAvailable ? "border-emerald-300 bg-emerald-50" : "border-amber-300 bg-amber-50"}`}>
        <h2 className="font-semibold text-slate-900">{predictionAvailable ? "Verified model available" : "Flood prediction unavailable"}</h2>
        {!predictionAvailable && (
          <>
            <p className="mt-2 text-sm text-slate-700">Flood prediction is currently unavailable. A verified Phase 3 model and validated training data are required.</p>
            <ul className="mt-2 list-disc pl-5 text-sm text-slate-700">
              {(selectedStatus?.missing_requirements || []).map((item) => <li key={item}>{item}</li>)}
            </ul>
          </>
        )}
        {predictionAvailable && <p className="mt-1 text-sm">Model version: {selectedStatus.model_version}</p>}
      </section>

      <div className="mt-6 grid gap-6 xl:grid-cols-2">
        <section className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Select Prediction Location</h2>
          <p className="my-2 text-sm text-slate-600">Click the map or enter coordinates. No flood-risk layer is shown without verified data.</p>
          <LocationPicker
            selected={values.latitude && values.longitude ? { latitude: Number(values.latitude), longitude: Number(values.longitude) } : null}
            onSelect={setLocation}
          />
          <div className="mt-3 grid grid-cols-2 gap-3">
            <label className="text-sm">Latitude
              <input required type="number" step="any" min="-90" max="90" value={values.latitude} onChange={(event) => setField("latitude", event.target.value)} className="mt-1 w-full rounded border px-3 py-2" />
            </label>
            <label className="text-sm">Longitude
              <input required type="number" step="any" min="-180" max="180" value={values.longitude} onChange={(event) => setField("longitude", event.target.value)} className="mt-1 w-full rounded border px-3 py-2" />
            </label>
          </div>
          <button type="button" onClick={loadEnvironment} disabled={!values.latitude || !values.longitude} className="mt-3 rounded border border-aqua px-4 py-2 text-sm font-medium text-aqua disabled:opacity-40">
            Retrieve current environmental data
          </button>
          {environmentError && <p role="alert" className="mt-2 text-sm text-red-700">{environmentError}</p>}
          {environment && (
            <div className="mt-3 rounded bg-slate-50 p-3 text-xs text-slate-600">
              <p>{environment.data_type}</p>
              <p className="mt-1">Source: {environment.source}</p>
              <p className="mt-1">Current API values are displayed as environmental context only; daily/24-hour features are not auto-filled because their time windows differ.</p>
              <pre className="mt-2 max-h-40 overflow-auto">{JSON.stringify(environment.data.current || {}, null, 2)}</pre>
            </div>
          )}
        </section>

        <section className="rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Environmental Features</h2>
          <form onSubmit={submit} className="mt-4 space-y-3">
            <label className="block text-sm">Prediction workflow
              <select value={workflow} onChange={(event) => { setWorkflow(event.target.value); setPrediction(null); }} className="mt-1 block rounded border px-3 py-2">
                <option value="current_flood">Current flood detection</option>
                <option value="future_flood">Future flood prediction (24 hours)</option>
              </select>
            </label>
            <div className="grid gap-3 sm:grid-cols-2">
              {numericFields.map(([key, label]) => (
                <label key={key} className="text-sm">
                  {label}
                  <input required type="number" step="any" value={values[key]} onChange={(event) => setField(key, event.target.value)} className="mt-1 w-full rounded border px-3 py-2" />
                </label>
              ))}
              <label className="text-sm sm:col-span-2">Land-cover classification
                <input required value={values.land_cover_class} onChange={(event) => setField("land_cover_class", event.target.value)} className="mt-1 w-full rounded border px-3 py-2" />
              </label>
            </div>
            <p className="text-xs text-slate-500">Empty or unavailable measurements are not imputed by this form.</p>
            <button disabled={!predictionAvailable || submitting} className="rounded bg-aqua px-4 py-2 font-medium text-white disabled:cursor-not-allowed disabled:opacity-40">
              {submitting ? "Submitting..." : "Run prediction"}
            </button>
          </form>
          {predictionError && <p role="alert" className="mt-3 text-sm text-red-700">{predictionError}</p>}
          {prediction && (
            <div className="mt-4 rounded border border-slate-200 bg-slate-50 p-4">
              <h3 className="font-semibold">Model output — not a confirmed flood event</h3>
              <p>Classification: {prediction.classification === 1 ? "Flood class" : "Non-flood class"}</p>
              <p>Risk category: {prediction.risk_category}</p>
              <p>Flood probability: {(prediction.flood_probability * 100).toFixed(1)}%</p>
              <p>Location: {prediction.location.latitude}, {prediction.location.longitude}</p>
              <p>Model version: {prediction.model_version}</p>
              {prediction.prediction_horizon && <p>Prediction window: {prediction.prediction_horizon}</p>}
              <p>Timestamp: {prediction.prediction_timestamp}</p>
            </div>
          )}
        </section>
      </div>
    </PageState>
  );
}
