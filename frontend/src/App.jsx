import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import FloodPrediction from "./pages/FloodPrediction";
import FloodRiskMap from "./pages/FloodRiskMap";
import HistoricalFloodAnalysis from "./pages/HistoricalFloodAnalysis";
import Monitoring from "./pages/Monitoring";
import DisasterResponse from "./pages/DisasterResponse";
import Analytics from "./pages/Analytics";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="map" element={<FloodRiskMap />} />
        <Route path="predict" element={<FloodPrediction />} />
        <Route path="monitoring" element={<Monitoring />} />
        <Route path="response" element={<DisasterResponse />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="historical" element={<HistoricalFloodAnalysis />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
