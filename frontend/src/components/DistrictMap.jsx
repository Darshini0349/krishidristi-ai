import { useEffect } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from "react-leaflet";

const SAT = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}";
const LABELS = "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}";
const STREET = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";

function Fit({ bounds, center }) {
  const map = useMap();
  useEffect(() => {
    map.invalidateSize();
    if (bounds) map.fitBounds(bounds, { padding: [12, 12], animate: false });
    else if (center) map.setView(center, 10, { animate: false });
  }, [map, bounds, center]);
  return null;
}

// District map for the officer: satellite or street base, the Earth Engine crop-condition tiles,
// the district outline, and one dot per checked field (colour from colorOf(field)).
export default function DistrictMap({ bounds, center, layer, layerOpacity = 0.75, fields = [], colorOf, popup, satellite = true }) {
  return (
    <div className="area-map officer-map">
      <MapContainer center={center || [15.3, 76.0]} zoom={center ? 10 : 7} zoomSnap={0.25} className="leaflet-host">
        <TileLayer key={satellite ? "sat" : "street"} url={satellite ? SAT : STREET} maxZoom={19}
                   attribution={satellite ? "Imagery © Esri, Maxar, Earthstar Geographics" : "© OpenStreetMap contributors"} />
        {layer && <TileLayer key={layer.tiles} url={layer.tiles} opacity={layerOpacity} zIndex={4} maxZoom={19}
                             attribution="Crop condition: Sentinel-2 (ESA) and Dynamic World, Google Earth Engine" />}
        {layer?.outline && <TileLayer key={layer.outline} url={layer.outline} zIndex={5} maxZoom={19} />}
        {satellite && <TileLayer url={LABELS} zIndex={6} maxZoom={19} />}
        <Fit bounds={bounds} center={center} />
        {fields.map((f) => (
          <CircleMarker key={`${f.lat},${f.lon}`} center={[f.lat, f.lon]} radius={7}
                        pathOptions={{ color: "#ffffff", weight: 2, fillColor: colorOf(f), fillOpacity: 1 }}>
            {popup && <Popup>{popup(f)}</Popup>}
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
