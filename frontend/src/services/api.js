const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:5000").replace(/\/$/, "");

async function request(path) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { Accept: "application/json" },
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
  systemStatus: () => request("/api/system-status"),
};
