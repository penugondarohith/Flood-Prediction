import { MapContainer, TileLayer } from "react-leaflet";

export default function FloodRiskMap() {
  return (
    <div>
      <h1 className="text-2xl font-bold text-navy">Flood Risk Map</h1>
      <p className="mt-2 text-sm text-slate-600">Base map only. No susceptibility data has been generated in Phase 1.</p>
      <div className="mt-6 h-[500px] overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
        <MapContainer center={[22.5937, 78.9629]} zoom={5} scrollWheelZoom className="h-full w-full">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
        </MapContainer>
      </div>
    </div>
  );
}
