import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import FloodDetection from "./pages/FloodDetection";
import FloodPrediction from "./pages/FloodPrediction";
import FloodRiskMap from "./pages/FloodRiskMap";
import HistoricalFloodAnalysis from "./pages/HistoricalFloodAnalysis";
import EnvironmentalData from "./pages/EnvironmentalData";
import ModelPerformance from "./pages/ModelPerformance";
import AboutProject from "./pages/AboutProject";
import Monitoring from "./pages/Monitoring";
import AlertCenter from "./pages/AlertCenter";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="detection" element={<FloodDetection />} />
        <Route path="prediction" element={<FloodPrediction />} />
        <Route path="risk-map" element={<FloodRiskMap />} />
        <Route path="historical" element={<HistoricalFloodAnalysis />} />
        <Route path="environmental" element={<EnvironmentalData />} />
        <Route path="monitoring" element={<Monitoring />} />
        <Route path="alerts" element={<AlertCenter />} />
        <Route path="performance" element={<ModelPerformance />} />
        <Route path="about" element={<AboutProject />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
