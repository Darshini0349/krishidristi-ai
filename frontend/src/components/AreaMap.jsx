import { useEffect, useMemo } from "react";
import {
  CircleMarker, ImageOverlay, MapContainer, Polygon, Polyline, Rectangle, TileLayer, useMap, useMapEvents,
} from "react-leaflet";

const SAT = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}";
const SAT_ATTR = "Imagery © Esri, Maxar, Earthstar Geographics";
// Town / district names drawn on top of the satellite photo (free, no key). Small villages are on the "Map" view.
const LABELS = "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}";
const STREET = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const STREET_ATTR = "© OpenStreetMap contributors";
const OUTLINE = { color: "#ffeb3b", weight: 3, fillColor: "#ffeb3b", fillOpacity: 0.18 };

function Fit({ bounds, maxZoom = 18 }) {
  const map = useMap();
  useEffect(() => {
    if (!bounds) return undefined;
    const fit = () => { map.invalidateSize(); map.fitBounds(bounds, { padding: [16, 16], maxZoom, animate: false }); };
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(map.getContainer());
    return () => ro.disconnect();
  }, [map, bounds, maxZoom]);
  return null;
}

function FlyTo({ focus, zoom }) {
  const map = useMap();
  useEffect(() => {
    if (focus) map.flyTo([focus.lat, focus.lon], focus.zoom || zoom, { duration: 1 });
  }, [map, focus, zoom]);
  return null;
}

// Tells the page where the middle of the map is after the farmer moves or zooms it
function Moves({ onCenter }) {
  const map = useMapEvents({
    moveend: () => {
      const c = map.getCenter();
      onCenter({ lat: c.lat, lon: c.lng, zoom: map.getZoom() });
    },
  });
  return null;
}

function Clicks({ onPick }) {
  useMapEvents({ click: (e) => onPick && onPick({ lat: e.latlng.lat, lon: e.latlng.lng }) });
  return null;
}

// Satellite map with optional result layer, picked point, and field outline.
//   bounds      exported map area ([[s, w], [n, e]]) - the map fits it unless `focus` or `fitOutline` is given
//   focus       {lat, lon, zoom?}: fly there (the farmer's location, or their district)
//   outline     [{lat, lon}, ...] field corners;  drawing: show corner dots (while marking the field)
//   fitOutline  zoom to the outline (report mini-map)
export default function AreaMap({
  bounds, layerUrl, opacity = 0.7, picked, onPick, satellite = true, className = "", focus = null,
  outline = null, drawing = false, fitOutline = false, interactive = true, labels = true, onCenter = null,
}) {
  const center = bounds ? [(bounds[0][0] + bounds[1][0]) / 2, (bounds[0][1] + bounds[1][1]) / 2] : [22.5, 79.0];
  const pts = useMemo(() => (outline || []).map((p) => [p.lat, p.lon]), [outline]);
  const outlineBounds = useMemo(() => {
    if (!fitOutline || pts.length < 2) return null;
    const lats = pts.map((p) => p[0]);
    const lons = pts.map((p) => p[1]);
    return [[Math.min(...lats), Math.min(...lons)], [Math.max(...lats), Math.max(...lons)]];
  }, [fitOutline, pts]);

  return (
    <div className={`area-map ${className}`}>
      <MapContainer center={center} zoom={bounds ? 12 : 5} zoomSnap={0.25} className="leaflet-host" zoomControl={interactive}
                    dragging={interactive} scrollWheelZoom={interactive} doubleClickZoom={false} touchZoom={interactive}>
        <TileLayer key={satellite ? "sat" : "street"} url={satellite ? SAT : STREET} attribution={satellite ? SAT_ATTR : STREET_ATTR} maxZoom={19} />
        {satellite && labels && <TileLayer url={LABELS} maxZoom={19} zIndex={5} />}
        {bounds && !focus && !outlineBounds && <Fit bounds={bounds} />}
        {outlineBounds && <Fit bounds={outlineBounds} maxZoom={18} />}
        {focus && !outlineBounds && <FlyTo focus={focus} zoom={17} />}
        {bounds && layerUrl && <ImageOverlay url={layerUrl} bounds={bounds} opacity={opacity} className="pixelated" />}
        {bounds && <Rectangle bounds={bounds} pathOptions={{ color: "#ffffff", weight: 2, dashArray: "6 6", fill: false }} interactive={false} />}
        {pts.length >= 3 && <Polygon positions={pts} pathOptions={OUTLINE} interactive={false} />}
        {pts.length === 2 && <Polyline positions={pts} pathOptions={OUTLINE} interactive={false} />}
        {drawing && pts.map((p, i) => (
          <CircleMarker key={i} center={p} radius={i === pts.length - 1 ? 9 : 7} interactive={false}
                        pathOptions={{ color: "#1d2b1f", weight: 2, fillColor: "#ffeb3b", fillOpacity: 1 }} />
        ))}
        {picked && (
          <>
            <CircleMarker center={[picked.lat, picked.lon]} radius={16} pathOptions={{ color: "#ffffff", weight: 4, fill: false }} />
            <CircleMarker center={[picked.lat, picked.lon]} radius={6} pathOptions={{ color: "#ffffff", fillColor: "#e53935", fillOpacity: 1, weight: 2 }} />
          </>
        )}
        {onPick && <Clicks onPick={onPick} />}
        {onCenter && <Moves onCenter={onCenter} />}
      </MapContainer>
    </div>
  );
}
