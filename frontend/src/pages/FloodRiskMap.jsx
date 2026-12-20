import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import {
  CircleMarker,
  GeoJSON,
  MapContainer,
  Popup,
  TileLayer,
  useMap,
} from "react-leaflet";
import { api } from "../services/api";

const RISK_COLORS = {
  high: "#DC2626",
  medium: "#F97316",
  low: "#FACC15",
  no_significant_risk: "#16A34A",
  moderate: "#F97316",
  historical: "#3B82F6",
  unknown: "#9CA3AF",
};

function FitSelectedFeature({ geometry, latitude, longitude, focusPoint }) {
  const map = useMap();
  useEffect(() => {
    if (focusPoint && Number.isFinite(latitude) && Number.isFinite(longitude)) {
      map.setView([latitude, longitude], 12);
    } else if (geometry) {
      const layer = L.geoJSON({ type: "Feature", properties: {}, geometry });
      if (layer) map.fitBounds(layer.getBounds(), { padding: [24, 24], maxZoom: 10 });
    } else if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
      map.setView([latitude, longitude], 8);
    }
  }, [map, geometry, latitude, longitude, focusPoint]);
  return null;
}

function normalizedRisk(value) {
  const category = String(value || "").trim().toLowerCase();
  if (category === "high" || category === "high risk") return "high";
  if (category === "medium" || category === "moderate" || category === "medium risk" || category === "moderate risk") return "medium";
  if (category === "low" || category === "low risk") return "low";
  if (category === "no_significant_risk" || category === "no significant risk" || category === "no risk") return "no_significant_risk";
  if (category === "historical") return "historical";
  return "unknown";
}

function hasGeometry(feature) {
  return Boolean(feature?.geometry?.coordinates?.length);
}

function categoryLabel(category) {
  return {
    high: "HIGH RISK",
    medium: "MEDIUM RISK",
    moderate: "MEDIUM RISK",
    low: "LOW RISK",
    no_significant_risk: "NO SIGNIFICANT RISK",
    historical: "HISTORICAL EVENT",
    unknown: "UNKNOWN / INSUFFICIENT DATA",
  }[category];
}

function floodPixelPoint(feature, coordinates) {
  return L.circleMarker(coordinates, {
    radius: 3,
    color: RISK_COLORS.historical,
    fillColor: RISK_COLORS.historical,
    fillOpacity: 0.75,
    weight: 1,
  });
}

function floodPixelPopup(feature, layer) {
  const properties = feature.properties || {};
  const popup = document.createElement("div");
  [
    ["Observed flood extent pixel", ""],
    ["Event ID", properties.event_id],
    ["Event date", properties.event_date],
    ["Event end date", properties.event_end_date],
    ["Flood duration", properties.duration_days == null ? "Unavailable" : `${properties.duration_days} days`],
    ["Clear views", properties.clear_views_days == null ? "Unavailable" : `${properties.clear_views_days} days`],
    ["Clear-view percentage", properties.clear_percentage == null ? "Unavailable" : `${properties.clear_percentage}%`],
    ["Permanent water excluded", properties.jrc_perm_water === 0 ? "Yes" : "No"],
    ["Source", properties.source_dataset],
    ["License", properties.source_license],
  ].forEach(([label, value]) => {
    const line = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = label;
    line.append(strong, document.createTextNode(value ? `: ${value}` : ""));
    popup.append(line);
  });
  layer.bindPopup(popup);
}

export default function FloodRiskMap() {
  const [states, setStates] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [stateName, setStateName] = useState("");
  const [districtName, setDistrictName] = useState("");
  const [locationQuery, setLocationQuery] = useState("");
  const [cityName, setCityName] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [mapData, setMapData] = useState(null);
  const [riskSurfaceData, setRiskSurfaceData] = useState(null);
  const [selectedRiskFeature, setSelectedRiskFeature] = useState(null);
  const [loadingRiskSurface, setLoadingRiskSurface] = useState(true);
  const [historicalCoordinateData, setHistoricalCoordinateData] = useState(null);
  const [loadingHistoricalCoordinates, setLoadingHistoricalCoordinates] = useState(true);
  const [loadingStates, setLoadingStates] = useState(true);
  const [loadingDistricts, setLoadingDistricts] = useState(false);
  const [loadingMap, setLoadingMap] = useState(false);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");
  const [visibleLayers, setVisibleLayers] = useState({
    high: true,
    medium: true,
    low: true,
    no_significant_risk: true,
    historical: true,
    unknown: true,
    environmental: true,
  });
  const searchSequence = useRef(0);

  useEffect(() => {
    let active = true;
    setLoadingStates(true);
    api.locationStates()
      .then((result) => {
        if (active) setStates(result.states || []);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoadingStates(false);
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    api.floodRiskPredictions()
      .then((result) => {
        if (active) setRiskSurfaceData(result);
      })
      .catch((requestError) => {
        if (active) {
          setRiskSurfaceData({
            status: "UNAVAILABLE",
            features: [],
            summary: {},
            message: requestError.message,
          });
        }
      })
      .finally(() => {
        if (active) setLoadingRiskSurface(false);
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    api.floodRiskHistoricalCoordinates()
      .then((result) => {
        if (active) setHistoricalCoordinateData(result);
      })
      .catch((requestError) => {
        if (active) {
          setHistoricalCoordinateData({
            status: "UNAVAILABLE",
            count: 0,
            features: [],
            message: requestError.message,
          });
        }
      })
      .finally(() => {
        if (active) setLoadingHistoricalCoordinates(false);
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    setDistrictName("");
    setDistricts([]);
    setCityName("");
    if (!stateName) return () => { active = false; };
    setLoadingDistricts(true);
    api.locationDistricts(stateName)
      .then((result) => {
        if (active) setDistricts(result.districts || []);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoadingDistricts(false);
      });
    return () => { active = false; };
  }, [stateName]);

  const units = (mapData?.units || []).filter((unit) => visibleLayers[normalizedRisk(unit.risk_category)]);
  const historicalEvents = visibleLayers.historical ? (mapData?.historical_events || []) : [];
  const allRiskFeatures = riskSurfaceData?.features || [];
  const filteredRiskFeatures = allRiskFeatures.filter((feature) => {
    const properties = feature.properties || {};
    const matchesState = !mapData?.selected?.state
      || String(properties.state || "").toLowerCase() === mapData.selected.state.toLowerCase();
    const matchesDistrict = !mapData?.selected?.district
      || String(properties.district || "").toLowerCase() === mapData.selected.district.toLowerCase();
    return matchesState && matchesDistrict;
  });
  const riskFeaturesToRender = filteredRiskFeatures.filter((feature) =>
    visibleLayers[normalizedRisk(feature.properties?.risk_category)]);
  const riskCounts = filteredRiskFeatures.reduce((counts, feature) => {
    const category = normalizedRisk(feature.properties?.risk_category);
    counts[category] = (counts[category] || 0) + 1;
    return counts;
  }, { high: 0, medium: 0, low: 0, no_significant_risk: 0, historical: 0, unknown: 0 });
  const regionAssessedCount = riskCounts.high + riskCounts.medium + riskCounts.low + riskCounts.no_significant_risk;
  const regionCellCount = filteredRiskFeatures.length;
  const regionCoverage = regionCellCount ? regionAssessedCount / regionCellCount : 0;
  const riskOrder = ["high", "medium", "low", "no_significant_risk"];
  const regionRiskCategory = regionAssessedCount >= 3 && regionCoverage >= 0.6
    ? riskOrder.reduce((leading, category) =>
      riskCounts[category] > riskCounts[leading] ? category : leading, riskOrder[0])
    : "unknown";
  const regionProbabilities = filteredRiskFeatures
    .map((feature) => feature.properties?.flood_probability)
    .filter((value) => Number.isFinite(value));
  const regionProbability = regionProbabilities.length
    ? regionProbabilities.reduce((total, value) => total + value, 0) / regionProbabilities.length
    : null;
  const summary = allRiskFeatures.length
    ? {
      ...riskCounts,
      unknown: riskCounts.unknown || (mapData && filteredRiskFeatures.length === 0 ? 1 : 0),
      historical: mapData?.summary?.historical ?? historicalCoordinateData?.count ?? 0,
    }
    : {
      ...riskCounts,
      historical: mapData?.summary?.historical ?? historicalCoordinateData?.count ?? 0,
      unknown: mapData?.summary?.unknown || states.length,
    };
  const mappedUnitCount = summary.high + summary.medium + summary.low + summary.no_significant_risk + summary.unknown;
  const mappedCoverage = mappedUnitCount ? (mappedUnitCount - summary.unknown) / mappedUnitCount : 0;

  const orderedLocations = useMemo(() => {
    const order = { high: 0, medium: 1, moderate: 1, low: 2, no_significant_risk: 3, historical: 4, unknown: 5 };
    const unitLocations = units.map((unit) => ({
      category: normalizedRisk(unit.risk_category),
      name: unit.name,
      latitude: unit.latitude,
      longitude: unit.longitude,
      detail: unit,
    }));
    const riskLocations = filteredRiskFeatures.map((feature) => {
      const properties = feature.properties || {};
      return {
        category: normalizedRisk(properties.risk_category),
        name: properties.name || properties.cell_id || [properties.state, properties.district].filter(Boolean).join(" / ") || "Mapped area",
        latitude: properties.latitude,
        longitude: properties.longitude,
        geometry: feature.geometry,
        detail: properties,
      };
    });
    const eventLocations = historicalEvents.map((event) => ({
      category: "historical",
      name: [event.state, event.district].filter(Boolean).join(" / ") || `Event ${event.event_id || ""}`,
      latitude: event.latitude,
      longitude: event.longitude,
      detail: event,
    }));
    return [...unitLocations, ...riskLocations, ...eventLocations].sort((left, right) =>
      order[left.category] - order[right.category] || left.name.localeCompare(right.name));
  }, [units, filteredRiskFeatures, historicalEvents]);

  async function searchLocation(query = locationQuery) {
    const searchText = query || cityName;
    if (!searchText) {
      setError("Enter a location name or coordinates before searching.");
      return;
    }
    const sequence = ++searchSequence.current;
    setSearching(true);
    setError("");
    try {
      const result = await api.locationGeocode(searchText, stateName, districtName);
      if (sequence !== searchSequence.current) return;
      setSearchResults(result.results || []);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      if (sequence === searchSequence.current) setSearching(false);
    }
  }

  async function applySearch(event) {
    event?.preventDefault();
    setError("");
    if (!stateName) {
      setError("State is required.");
      return;
    }
    if (!districtName) {
      setError("District is required.");
      return;
    }
    let resultLocation = null;
    if (locationQuery.trim()) {
      setSearching(true);
      try {
        const searchResult = await api.locationGeocode(locationQuery, stateName, districtName);
        resultLocation = searchResult.results?.[0] || null;
        setSearchResults(searchResult.results || []);
      } catch (requestError) {
        setError(requestError.message);
        setSearching(false);
        return;
      } finally {
        setSearching(false);
      }
    }

    if (latitude && longitude) {
      const parsedLatitude = Number(latitude);
      const parsedLongitude = Number(longitude);
      if (!Number.isFinite(parsedLatitude) || parsedLatitude < 6 || parsedLatitude > 38
        || !Number.isFinite(parsedLongitude) || parsedLongitude < 68 || parsedLongitude > 98) {
        setError("Coordinates must be within the project India bounds.");
        return;
      }
    }

    setLoadingMap(true);
    try {
      const result = await api.floodRiskMap({
        state: stateName,
        district: districtName,
        ...(cityName ? { location: cityName } : {}),
        ...(latitude ? { latitude } : {}),
        ...(longitude ? { longitude } : {}),
        ...(resultLocation ? { search_latitude: resultLocation.latitude, search_longitude: resultLocation.longitude } : {}),
      });
      setMapData({
        ...result,
        selected: {
          ...result.selected,
          name: cityName || locationQuery || districtName,
          latitude: latitude ? Number(latitude) : (resultLocation?.latitude || result.selected?.latitude),
          longitude: longitude ? Number(longitude) : (resultLocation?.longitude || result.selected?.longitude),
          focus_location: Boolean((latitude && longitude) || resultLocation),
        },
      });
      setSelectedRiskFeature(null);
    } catch (requestError) {
      setError(requestError.message);
      setMapData(null);
    } finally {
      setLoadingMap(false);
    }
  }

  function resetFilters() {
    setStateName("");
    setDistrictName("");
    setDistricts([]);
    setLocationQuery("");
    setCityName("");
    setLatitude("");
    setLongitude("");
    setSearchResults([]);
    setMapData(null);
    setSelectedRiskFeature(null);
    setError("");
  }

  function selectSearchResult(result) {
    setLocationQuery(result.short_name || result.name);
    setCityName(result.city || result.short_name || "");
    setLatitude(String(result.latitude));
    setLongitude(String(result.longitude));
  }

  function zoomToLocation(location) {
    if (location.geometry) {
      setSelectedRiskFeature({
        type: "Feature",
        geometry: location.geometry,
        properties: location.detail,
      });
    }
    setMapData((current) => current ? {
      ...current,
      selected: {
        ...current.selected,
        name: location.name,
        latitude: location.latitude,
        longitude: location.longitude,
        focus_location: true,
        risk_category: location.category,
      },
    } : current);
  }

  const selectedUnit = mapData?.units?.[0];
  const selectedFeature = hasGeometry(selectedUnit)
    ? selectedUnit
    : districtName
      ? districts.find((item) => item.name.toLowerCase() === districtName.toLowerCase())
      : states.find((item) => item.name.toLowerCase() === stateName.toLowerCase());
  const selectedRisk = normalizedRisk(
    selectedRiskFeature?.properties?.risk_category
      || (mapData && regionRiskCategory !== "unknown" ? regionRiskCategory : null)
      || mapData?.selected?.risk_category
      || mapData?.units?.find((unit) => unit.geographic_id === selectedFeature?.geographic_id)?.risk_category
      || mapData?.overall_district_risk,
  );
  const selectedLayerCounts = {
    high: summary.high || 0,
    medium: summary.medium || 0,
    low: summary.low || 0,
    no_significant_risk: summary.no_significant_risk || 0,
    historical: historicalCoordinateData?.count || 0,
    unknown: summary.unknown || 0,
  };
  const visibleFloodPixelFeatures = visibleLayers.historical
    ? (historicalCoordinateData?.features || [])
    : [];

  return (
    <div>
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-aqua">India-wide model-backed flood assessment</p>
        <h1 className="mt-1 text-3xl font-bold text-navy">Flood Risk Map</h1>
        <p className="mt-2 text-sm text-slate-600">
          Current risk cells appear only when supported by a validated model and verified environmental inputs. Historical flood observations are shown separately in blue.
        </p>
      </header>

      <section className={`mt-4 rounded-lg border p-4 text-sm ${riskSurfaceData?.status === "AVAILABLE" ? "border-amber-300 bg-amber-50 text-amber-950" : "border-slate-300 bg-slate-100 text-slate-800"}`} aria-live="polite">
        <h2 className="font-semibold">
          {loadingRiskSurface ? "Checking current flood prediction availability…" : riskSurfaceData?.status === "AVAILABLE" ? "Model-backed current risk layer" : "Current flood prediction unavailable"}
        </h2>
        <p className="mt-1">
          {loadingRiskSurface
            ? "Loading verified model and environmental-grid status."
            : riskSurfaceData?.status === "AVAILABLE"
              ? `Showing ${Number(riskSurfaceData.assessed_units || 0).toLocaleString()} assessed grid cells from ${riskSurfaceData.data_source || "the configured environmental input grid"}. Prediction generated: ${riskSurfaceData.prediction_timestamp || "Unavailable"}.`
              : riskSurfaceData?.message || "Current risk is unavailable; areas without validated predictions remain grey. No synthetic risk values are shown."}
        </p>
        {riskSurfaceData?.status === "AVAILABLE" && (
          <p className="mt-1">
            Risk tiers are provisional and not for operational use until probability calibration and thresholds are validated. Coverage: {((riskSurfaceData.data_coverage || 0) * 100).toFixed(1)}%; environmental data timestamp: {riskSurfaceData.data_timestamp || "Unavailable"}.
          </p>
        )}
      </section>

      <section className="mt-4 rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-900" aria-live="polite">
        <h2 className="font-semibold">Observed Flood-Related Locations</h2>
        <p className="mt-1">
          Pixel coordinates are taken from mapped flood extent and exclude permanent water. Current model assessments remain a separate map layer.
        </p>
        <p className="mt-2">
          {loadingHistoricalCoordinates
            ? "Loading verified historical flood pixels…"
            : historicalCoordinateData?.status === "AVAILABLE"
              ? historicalCoordinateData.truncated
                ? `Showing ${Number(historicalCoordinateData.count).toLocaleString()} of ${Number(historicalCoordinateData.total_count).toLocaleString()} verified pixel locations for map performance. Full-resolution files retain all extracted pixels.`
                : `${Number(historicalCoordinateData.count).toLocaleString()} verified historical flood-pixel locations loaded.`
              : historicalCoordinateData?.message || "No verified historical flood pixels are available; no historical markers are shown."}
        </p>
      </section>

      <form onSubmit={applySearch} className="mt-5 rounded-lg bg-white p-4 shadow-sm">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
          <label className="text-sm">State <span className="text-red-600">*</span>
            <select required value={stateName} onChange={(event) => setStateName(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2">
              <option value="">Select state / UT</option>
              {states.map((state) => <option key={state.geographic_id || state.name} value={state.name}>{state.name}</option>)}
            </select>
          </label>
          <label className="text-sm">District <span className="text-red-600">*</span>
            <select required value={districtName} onChange={(event) => setDistrictName(event.target.value)} disabled={!stateName || loadingDistricts} className="mt-1 block w-full rounded border px-3 py-2">
              <option value="">Select district</option>
              {districts.map((district) => <option key={district.geographic_id || district.name} value={district.name}>{district.name}</option>)}
            </select>
          </label>
          <label className="text-sm">City, town, or village
            <input value={cityName} onChange={(event) => setCityName(event.target.value)} placeholder="Optional" className="mt-1 block w-full rounded border px-3 py-2" />
          </label>
          <label className="text-sm">Specific location search
            <input value={locationQuery} onChange={(event) => setLocationQuery(event.target.value)} placeholder="Location or place name" className="mt-1 block w-full rounded border px-3 py-2" />
          </label>
          <div className="grid grid-cols-2 gap-2">
            <label className="text-sm">Latitude
              <input type="number" step="any" min="-90" max="90" value={latitude} onChange={(event) => setLatitude(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" />
            </label>
            <label className="text-sm">Longitude
              <input type="number" step="any" min="-180" max="180" value={longitude} onChange={(event) => setLongitude(event.target.value)} className="mt-1 block w-full rounded border px-3 py-2" />
            </label>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="submit" disabled={loadingMap || loadingStates || loadingDistricts} className="rounded bg-aqua px-4 py-2 text-sm font-medium text-white disabled:opacity-50">
            {loadingMap ? "Assessing…" : "Search Location"}
          </button>
          <button type="button" disabled={searching || !locationQuery} onClick={() => searchLocation()} className="rounded border border-aqua px-4 py-2 text-sm text-aqua disabled:opacity-50">
            {searching ? "Searching…" : "Search by Name"}
          </button>
          <button type="button" onClick={resetFilters} className="rounded border border-slate-300 px-4 py-2 text-sm text-slate-700">Reset Filters</button>
        </div>
        {searchResults.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {searchResults.map((result, index) => (
              <button type="button" key={`${result.latitude}-${result.longitude}-${index}`} onClick={() => selectSearchResult(result)} className="max-w-xs rounded border px-3 py-2 text-left text-xs hover:border-aqua">
                {result.short_name || result.name}
              </button>
            ))}
          </div>
        )}
      </form>

      <div className="mt-4 grid grid-cols-2 gap-2 rounded-lg bg-white p-4 shadow-sm sm:grid-cols-5" aria-label="Map category filters">
        {[
          ["high", "HIGH RISK"],
          ["medium", "MEDIUM RISK"],
          ["low", "LOW RISK"],
          ["no_significant_risk", "NO SIGNIFICANT RISK"],
          ["historical", "OBSERVED FLOOD PIXELS"],
          ["unknown", "UNKNOWN"],
        ].map(([category, label]) => (
          <button
            key={category}
            type="button"
            aria-pressed={visibleLayers[category]}
            onClick={() => setVisibleLayers((current) => ({ ...current, [category]: !current[category] }))}
            className={`rounded border px-3 py-2 text-xs font-semibold ${visibleLayers[category] ? "opacity-100" : "opacity-40"}`}
            style={{ borderColor: RISK_COLORS[category], color: RISK_COLORS[category] }}
            title={category === "historical"
              ? `${selectedLayerCounts.historical} verified observed flood-pixel markers`
              : `${selectedLayerCounts[category]} ${label.toLowerCase()} ${selectedLayerCounts[category] === 1 ? "area" : "areas"} available in the current map data`}
          >
            <span className="mr-2 inline-block h-3 w-3 rounded-full" style={{ backgroundColor: RISK_COLORS[category] }} />
            {label} ({selectedLayerCounts[category]})
          </button>
        ))}
        <label className="col-span-2 flex items-center gap-2 text-xs text-slate-700 sm:col-span-5">
          <input
            type="checkbox"
            checked={visibleLayers.environmental}
            onChange={(event) => setVisibleLayers((current) => ({ ...current, environmental: event.target.checked }))}
          />
          Show environmental measurements in risk-cell popups when available
        </label>
      </div>

      {error && <p role="alert" className="mt-4 rounded border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</p>}
      {loadingStates && <p className="mt-4 text-sm text-slate-600">Loading authoritative state boundaries…</p>}

      <div className="mt-4">
        <div className="h-[560px] overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
          <MapContainer center={[22.5937, 78.9629]} zoom={5} scrollWheelZoom preferCanvas className="h-full w-full">
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {allRiskFeatures.length === 0 && visibleLayers.unknown && states.map((state) => (
              <GeoJSON
                key={state.geographic_id || state.name}
                data={{ type: "Feature", properties: { name: state.name }, geometry: state.geometry }}
                style={{
                  color: RISK_COLORS.unknown,
                  fillColor: RISK_COLORS.unknown,
                  fillOpacity: 0.2,
                  weight: state.name.toLowerCase() === stateName.toLowerCase() ? 3 : 1,
                }}
              >
                <Popup>
                  <strong>{state.name}</strong><br />
                  Current flood prediction unavailable; this state is shown as unknown.
                </Popup>
              </GeoJSON>
            ))}
            {riskFeaturesToRender.map((feature, index) => {
              const properties = feature.properties || {};
              const category = normalizedRisk(properties.risk_category);
              const featureId = feature.id || properties.cell_id || `${properties.state || ""}-${properties.district || ""}-${index}`;
              return (
                <GeoJSON
                  key={`risk-grid-${featureId}`}
                  data={feature}
                  style={{
                    color: RISK_COLORS[category],
                    fillColor: RISK_COLORS[category],
                    fillOpacity: selectedRiskFeature?.properties?.cell_id
                      && selectedRiskFeature.properties.cell_id === properties.cell_id ? 0.78 : 0.62,
                    weight: selectedRiskFeature?.properties?.cell_id
                      && selectedRiskFeature.properties.cell_id === properties.cell_id ? 3 : 1,
                  }}
                  onEachFeature={(geoFeature, layer) => {
                    layer.on("click", () => setSelectedRiskFeature(geoFeature));
                  }}
                >
                  <Popup>
                    <strong>{properties.name || properties.cell_id || "Flood-risk grid cell"}</strong>
                    <br />State: {properties.state || "Not recorded"}
                    <br />District: {properties.district || "Not recorded"}
                    <br />Risk: {categoryLabel(category)}
                    <br />Flood probability: {properties.flood_probability == null ? "Unavailable" : `${(properties.flood_probability * 100).toFixed(1)}%`}
                    {visibleLayers.environmental && <>
                      <br />Rainfall: {properties.rainfall_mm == null ? "Unavailable" : `${properties.rainfall_mm} mm`}
                      <br />Elevation: {properties.elevation_m == null ? "Unavailable" : `${properties.elevation_m} m`}
                      <br />Slope: {properties.slope_degrees == null ? "Unavailable" : `${properties.slope_degrees}°`}
                      <br />River distance: {properties.river_distance_m == null ? "Unavailable" : `${properties.river_distance_m} m`}
                    </>}
                    <br />Environmental source: {riskSurfaceData?.data_source || "Unavailable"}
                    <br />Environmental data time: {riskSurfaceData?.data_timestamp || "Unavailable"}
                    <br />Model: {properties.model_version || "Unavailable"}
                    <br />Prediction time: {properties.prediction_timestamp || "Unavailable"}
                    {properties.missing_data_status && <><br />Data status: {properties.missing_data_status}</>}
                  </Popup>
                </GeoJSON>
              );
            })}
            {allRiskFeatures.length === 0 && units.filter(hasGeometry).map((unit) => (
              <GeoJSON
                key={unit.geographic_id}
                data={{ type: "Feature", properties: { name: unit.name }, geometry: unit.geometry }}
                style={{
                  color: RISK_COLORS[normalizedRisk(unit.risk_category)],
                  fillColor: RISK_COLORS[normalizedRisk(unit.risk_category)],
                  fillOpacity: unit.geographic_id === selectedFeature?.geographic_id ? 0.52 : 0.35,
                  weight: unit.geographic_id === selectedFeature?.geographic_id ? 4 : 2,
                }}
              >
                <Popup>
                  <strong>{unit.name}</strong>
                  <br />State: {unit.state}
                  <br />District: {unit.district || "Not specified"}
                  <br />Risk: {categoryLabel(normalizedRisk(unit.risk_category))}
                  <br />Probability/confidence: {unit.probability != null ? `${(unit.probability * 100).toFixed(1)}%` : "Unavailable"}
                  <br />Rainfall: {unit.rainfall != null ? `${unit.rainfall} mm` : "Unavailable"}
                  <br />Elevation/slope/river distance: Unavailable
                  <br />Historical flood events: {unit.historical_event_count}
                  <br />Source: {unit.environmental_source}
                  <br />Assessment: {unit.assessment_timestamp || "Unavailable"}
                  <br />Missing data: {unit.missing_data_status}
                </Popup>
              </GeoJSON>
            ))}
            {allRiskFeatures.length === 0 && mapData && hasGeometry(selectedFeature) && !hasGeometry(selectedUnit) && visibleLayers[selectedRisk] && (
              <GeoJSON
                key={`selected-boundary-${selectedFeature.geographic_id}`}
                data={{ type: "Feature", properties: { name: selectedFeature.name }, geometry: selectedFeature.geometry }}
                style={{
                  color: RISK_COLORS[selectedRisk],
                  fillColor: RISK_COLORS[selectedRisk],
                  fillOpacity: 0.52,
                  weight: 4,
                }}
              >
                <Popup>
                  <strong>{selectedFeature.name}</strong>
                  <br />State: {stateName}
                  <br />District: {districtName || "Not specified"}
                  <br />Risk: {categoryLabel(selectedRisk)}
                  <br />Boundary source: geoBoundaries gbOpen
                  <br />Risk assessment: {selectedUnit?.missing_data_status || "Unavailable"}
                </Popup>
              </GeoJSON>
            )}
            {historicalEvents.map((event, index) => (
              <CircleMarker
                key={`historical-${event.event_id || index}-${event.event_date}`}
                center={[event.latitude, event.longitude]}
                radius={7}
                pathOptions={{ color: RISK_COLORS.historical, fillColor: RISK_COLORS.historical, fillOpacity: 0.9 }}
              >
                <Popup>
                  <strong>Historical flood event</strong>
                  <br />State: {event.state || "Not recorded"}
                  <br />District: {event.district || "Not recorded"}
                  <br />Location: {[event.state, event.district].filter(Boolean).join(" / ") || "Coordinates"}
                  <br />Event date: {event.event_date}
                  <br />Source: {event.source || event.label_source}
                  <br />This event is not a current risk classification.
                </Popup>
              </CircleMarker>
            ))}
            {visibleFloodPixelFeatures.length > 0 && (
              <GeoJSON
                key={`gfd-pixels-${visibleFloodPixelFeatures.length}`}
                data={{ type: "FeatureCollection", features: visibleFloodPixelFeatures }}
                pointToLayer={floodPixelPoint}
                onEachFeature={floodPixelPopup}
              />
            )}
            {mapData?.selected?.latitude != null && mapData?.selected?.longitude != null && (
              <CircleMarker
                center={[mapData.selected.latitude, mapData.selected.longitude]}
                radius={11}
                pathOptions={{
                  color: "#0F172A",
                  fillColor: RISK_COLORS[selectedRisk],
                  fillOpacity: 0.9,
                  weight: 3,
                }}
              >
                <Popup>
                  <strong>{mapData.selected.name}</strong>
                  <br />State: {mapData.selected.state}
                  <br />District: {mapData.selected.district || "Not specified"}
                  <br />Coordinates: {mapData.selected.latitude}, {mapData.selected.longitude}
                  <br />Category: {categoryLabel(selectedRisk)}
                  <br />Probability: {mapData.units?.[0]?.probability != null ? `${(mapData.units[0].probability * 100).toFixed(1)}%` : "Unavailable"}
                  <br />This marker uses only the verified selected-area assessment.
                </Popup>
              </CircleMarker>
            )}
            {(mapData && selectedFeature || selectedRiskFeature) && (
              <FitSelectedFeature
                geometry={selectedRiskFeature?.geometry || selectedFeature.geometry}
                latitude={selectedRiskFeature?.properties?.latitude ?? mapData?.selected?.latitude ?? selectedFeature?.latitude}
                longitude={selectedRiskFeature?.properties?.longitude ?? mapData?.selected?.longitude ?? selectedFeature?.longitude}
                focusPoint={!selectedRiskFeature && Boolean(mapData?.selected?.focus_location)}
              />
            )}
          </MapContainer>
        </div>

        <aside className="mt-4 space-y-3 rounded-lg bg-white p-4 shadow-sm">
          <h2 className="font-semibold text-navy">Categorized locations</h2>
          {orderedLocations.length === 0 && (
            <p className="rounded bg-slate-50 p-3 text-sm text-slate-600">
              Select a state and district to load available boundaries, environmental measurements, and historical records.
            </p>
          )}
          {["high", "medium", "low", "no_significant_risk", "historical", "unknown"].map((category) => {
            const locations = orderedLocations.filter((item) => item.category === category);
            if (!locations.length) return null;
            return (
              <section key={category}>
                <h3 className="text-xs font-bold" style={{ color: RISK_COLORS[category] }}>{categoryLabel(category)}</h3>
                <div className="mt-1 space-y-1">
                  {locations.slice(0, 50).map((location, index) => (
                    <button
                      type="button"
                      key={`${category}-${location.name}-${index}`}
                      onClick={() => zoomToLocation(location)}
                      className="block w-full rounded border px-2 py-2 text-left text-xs text-slate-700 hover:border-aqua"
                    >
                      {location.name}
                      {location.detail?.event_date && <span className="block text-slate-500">{location.detail.event_date}</span>}
                      {location.detail?.probability != null && <span className="block text-slate-500">{(location.detail.probability * 100).toFixed(1)}% probability</span>}
                    </button>
                  ))}
                  {locations.length > 50 && (
                    <p className="text-xs text-slate-500">Showing 50 of {locations.length} mapped locations.</p>
                  )}
                </div>
              </section>
            );
          })}
        </aside>
      </div>

      <section className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6" aria-label="Flood risk summary">
        {[
          ["high", "High-risk areas", summary.high],
          ["medium", "Medium-risk areas", summary.medium],
          ["low", "Low-risk areas", summary.low],
          ["no_significant_risk", "No significant risk", summary.no_significant_risk],
          ["historical", "Historical flood events", summary.historical],
          ["unknown", "Unknown / insufficient data", summary.unknown],
        ].map(([category, title, value]) => (
          <article key={category} className="rounded-lg border-l-4 bg-white p-4 shadow-sm" style={{ borderLeftColor: RISK_COLORS[category] }}>
            <p className="text-sm text-slate-500">{title}</p>
            <p className="mt-1 text-2xl font-bold text-navy">{value}</p>
          </article>
        ))}
      </section>

      {mapData && (
        <section className="mt-4 rounded-lg bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-navy">Selected area assessment</h2>
          <p className="mt-2 inline-flex items-center gap-2 rounded border px-3 py-2 text-sm font-semibold" style={{ borderColor: RISK_COLORS[selectedRisk], color: RISK_COLORS[selectedRisk] }}>
            <span className="h-3 w-3 rounded-full" style={{ backgroundColor: RISK_COLORS[selectedRisk] }} />
            {categoryLabel(selectedRisk)}
          </p>
          <div className="mt-3 grid gap-3 text-sm text-slate-700 sm:grid-cols-2 xl:grid-cols-4">
            <p><strong>State:</strong> {mapData.selected?.state || stateName || "Not selected"}</p>
            <p><strong>District:</strong> {mapData.selected?.district || districtName || "Not selected"}</p>
            <p><strong>Location:</strong> {mapData.selected?.name || "District boundary"}</p>
            <p><strong>Grid cells in selected area:</strong> {regionCellCount}</p>
            <p><strong>Validated cell coverage:</strong> {((regionCellCount ? regionCoverage : mappedCoverage) * 100).toFixed(1)}%</p>
            <p><strong>Overall district risk:</strong> {categoryLabel(mapData && regionRiskCategory !== "unknown" ? regionRiskCategory : normalizedRisk(mapData.overall_district_risk))}</p>
            <p><strong>Mean flood probability:</strong> {regionProbability == null ? "Unavailable" : `${(regionProbability * 100).toFixed(1)}%`}</p>
            <p><strong>Latest assessment:</strong> {riskSurfaceData?.prediction_timestamp || mapData.latest_assessment || "Unavailable"}</p>
            <p><strong>Data source:</strong> {riskSurfaceData?.data_source || mapData.data_source}</p>
          </div>
          <p className="mt-3 text-xs text-slate-500">
            District category uses the most frequent assessed grid-cell tier only when at least 3 cells are assessed and at least 60% of the selected grid cells have valid predictions. This is cell-count coverage, not area-weighted risk.
          </p>
        </section>
      )}
    </div>
  );
}
