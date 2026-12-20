const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:5000").replace(/\/$/, "");

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { Accept: "application/json" },
    ...options,
  });
  const payload = await response.json();

  if (!response.ok) {
    throw new Error(payload.message || payload.error || `API request failed with status ${response.status}`);
  }
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new Error("The backend returned an invalid JSON response.");
  }

  return payload;
}

function monitoringRequest(path, options = {}) {
  const token = sessionStorage.getItem("monitoringOperatorToken");
  return request(path, {
    ...options,
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { "X-Monitoring-Token": token } : {}),
      ...options.headers,
    },
  });
}

export const api = {
  locationStates: () => request("/api/locations/states"),
  locationDistricts: (state) =>
    request(`/api/locations/districts?state=${encodeURIComponent(state)}`),
  locationGeocode: (query, state, district) =>
    request(`/api/locations/geocode?q=${encodeURIComponent(query)}&state=${encodeURIComponent(state || "")}&district=${encodeURIComponent(district || "")}`),
  floodRiskMap: (filters = {}) => {
    const query = new URLSearchParams(filters).toString();
    return request(`/api/flood-risk/map${query ? `?${query}` : ""}`);
  },
  floodRiskPredictions: () => request("/api/flood-risk/predictions"),
  floodRiskSummary: (filters = {}) => {
    const query = new URLSearchParams(filters).toString();
    return request(`/api/flood-risk/summary${query ? `?${query}` : ""}`);
  },
  floodRiskHistorical: (filters = {}) => {
    const query = new URLSearchParams(filters).toString();
    return request(`/api/flood-risk/historical${query ? `?${query}` : ""}`);
  },
  floodRiskHistoricalCoordinates: () => request("/api/flood-risk/historical/coordinates"),
  datasetSummary: () => request("/api/datasets/summary"),
  environmentHistorical: (latitude, longitude, startDate, endDate) =>
    request(`/api/environment/historical?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}&start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`),
  predictCurrent: (payload) => request("/api/prediction/current-flood", {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }),
  predictFuture: (payload) => request("/api/prediction/future-flood", {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }),
  dashboardOverview: () => request("/api/dashboard/overview"),
  historicalFloods: (filters = {}) => {
    const query = new URLSearchParams(filters).toString();
    return request(`/api/flood/historical${query ? `?${query}` : ""}`);
  },
  floodModelStatus: () => request("/api/flood/model-status"),
  environmentalData: (latitude, longitude) =>
    request(`/api/environmental-data?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}`),
  monitoringRiskAssessments: (locationId) =>
    monitoringRequest(`/api/monitoring/risk-assessments${locationId ? `?location_id=${encodeURIComponent(locationId)}` : ""}`),
  monitoringLocations: () => monitoringRequest("/api/monitoring/locations"),
  addMonitoringLocation: (payload) => monitoringRequest("/api/monitoring/locations", {
    method: "POST",
    body: JSON.stringify(payload),
  }),
  removeMonitoringLocation: (locationId) => monitoringRequest(`/api/monitoring/locations/${locationId}`, {
    method: "DELETE",
  }),
  refreshMonitoringLocation: (locationId) => monitoringRequest(`/api/monitoring/locations/${locationId}/refresh`, {
    method: "POST",
  }),
  refreshAllMonitoringLocations: () => monitoringRequest("/api/monitoring/refresh", {
    method: "POST",
  }),
  monitoringHistory: (locationId, filters = {}) => {
    const query = new URLSearchParams(filters).toString();
    return monitoringRequest(`/api/monitoring/locations/${locationId}/history${query ? `?${query}` : ""}`);
  },
  monitoringStatus: () => monitoringRequest("/api/monitoring/status"),
  monitoringSources: () => monitoringRequest("/api/monitoring/sources"),
  monitoringAlerts: (filters = {}) => {
    const query = new URLSearchParams(filters).toString();
    return monitoringRequest(`/api/monitoring/alerts${query ? `?${query}` : ""}`);
  },
  acknowledgeMonitoringAlert: (alertId) => monitoringRequest(`/api/monitoring/alerts/${alertId}/acknowledge`, {
    method: "POST",
  }),
};
