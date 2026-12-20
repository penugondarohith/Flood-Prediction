const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:5000").replace(/\/$/, "");

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { Accept: "application/json" },
    ...options,
  });

  if (!response.ok) {
    throw new Error(`API request failed with status ${response.status}`);
  }

  return response.json();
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
  systemStatus: () => request("/api/system-status"),
};
