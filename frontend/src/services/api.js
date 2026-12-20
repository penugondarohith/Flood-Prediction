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
  health: () => request("/api/health"),
  projectInfo: () => request("/api/project-info"),
  datasets: () => request("/api/datasets"),
  datasetStatus: () => request("/api/datasets/status"),
  datasetSummary: () => request("/api/datasets/summary"),
  datasetDetail: (datasetId) => request(`/api/datasets/${encodeURIComponent(datasetId)}`),
  environmentCurrent: (latitude, longitude) =>
    request(`/api/environment/current?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}`),
  environmentForecast: (latitude, longitude) =>
    request(`/api/environment/forecast?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}`),
  environmentHistorical: (latitude, longitude, startDate, endDate) =>
    request(`/api/environment/historical?latitude=${latitude}&longitude=${longitude}&start_date=${startDate}&end_date=${endDate}`),
  riverDischarge: (latitude, longitude) =>
    request(`/api/environment/river-discharge?latitude=${latitude}&longitude=${longitude}`),
  trainingSummary: () => request("/api/training-data/summary"),
  prepareTraining: () => request("/api/training/prepare", { method: "POST" }),
  trainCurrent: () => request("/api/training/current-flood", { method: "POST" }),
  trainFuture: () => request("/api/training/future-flood", { method: "POST" }),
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
  floodLocations: (filters = {}) => {
    const query = new URLSearchParams(filters).toString();
    return request(`/api/flood/locations${query ? `?${query}` : ""}`);
  },
  floodModelStatus: () => request("/api/flood/model-status"),
  environmentalData: (latitude, longitude) =>
    request(`/api/environmental-data?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}`),
  systemStatus: () => request("/api/system-status"),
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
