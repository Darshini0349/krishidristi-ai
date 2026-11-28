import { Link, NavLink, Route, Routes } from "react-router-dom";
import OfficerDistrict from "./OfficerDistrict.jsx";
import OfficerArea from "./OfficerArea.jsx";
import Accuracy from "./Accuracy.jsx";

const TABS = [
  { to: "/officer", label: "My district", end: true },
  { to: "/officer/accuracy", label: "Accuracy" },
  { to: "/officer/area", label: "Pilot area maps" },
];

// Officer dashboard: one district (checked fields + satellite crop condition), accuracy, pilot-area maps
export default function Officer() {
  return (
    <div className="officer">
      <header className="o-top">
        <div>
          <h1>KrishiDrishti officer dashboard</h1>
          <nav className="o-nav" aria-label="Dashboard sections">
            {TABS.map((t) => (
              <NavLink key={t.to} to={t.to} end={t.end} className={({ isActive }) => (isActive ? "on" : "")}>{t.label}</NavLink>
            ))}
          </nav>
        </div>
        <div className="o-actions">
          <Link className="o-btn ghost" to="/">Farmer app</Link>
        </div>
      </header>
      <Routes>
        <Route path="/officer/accuracy" element={<Accuracy />} />
        <Route path="/officer/area" element={<OfficerArea />} />
        <Route path="*" element={<OfficerDistrict />} />
      </Routes>
    </div>
  );
}
