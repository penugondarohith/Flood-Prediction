import { MapContainer, Marker, TileLayer, useMapEvents } from "react-leaflet";

function ClickHandler({ onSelect }) {
  useMapEvents({
    click(event) {
      onSelect({
        latitude: Number(event.latlng.lat.toFixed(6)),
        longitude: Number(event.latlng.lng.toFixed(6)),
      });
    },
  });
  return null;
}

export default function LocationPicker({ selected, onSelect, height = "360px" }) {
  const center = selected
    ? [selected.latitude, selected.longitude]
    : [22.5937, 78.9629];

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200" style={{ height }}>
      <MapContainer center={center} zoom={selected ? 8 : 5} scrollWheelZoom className="h-full w-full">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ClickHandler onSelect={onSelect} />
        {selected && <Marker position={[selected.latitude, selected.longitude]} />}
      </MapContainer>
    </div>
  );
}
