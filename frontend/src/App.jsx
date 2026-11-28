import { createContext, useContext, useEffect, useState } from "react";
import { Link, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { useLang } from "./i18n/index.jsx";
import { LANGS } from "./i18n/strings.js";
import { api } from "./lib/api.js";
import { Back, Globe } from "./components/Icons.jsx";
import LanguagePick from "./pages/LanguagePick.jsx";
import Home from "./pages/Home.jsx";
import DistrictPick from "./pages/DistrictPick.jsx";
import MapPick from "./pages/MapPick.jsx";
import FieldReport from "./pages/FieldReport.jsx";
import Officer from "./pages/Officer.jsx";

const MetaContext = createContext(null);
export const useMeta = () => useContext(MetaContext);

function TopBar() {
  const { t, lang, setLang } = useLang();
  const loc = useLocation();
  const nav = useNavigate();
  const home = loc.pathname === "/";
  return (
    <header className="topbar">
      {home ? (
        <Link to="/" className="brand">
          <span className="brand-mark" aria-hidden="true">🌱</span>
          <span>{t("ui.app_name")}</span>
        </Link>
      ) : (
        <button className="icon-btn" onClick={() => nav(-1)} aria-label={t("ui.back")}>
          <Back /> <span>{t("ui.back")}</span>
        </button>
      )}
      <button className="lang-btn" onClick={() => setLang(null)} aria-label={t("ui.change_language")}>
        <Globe /> {LANGS.find((l) => l.code === lang)?.name}
      </button>
    </header>
  );
}

export default function App() {
  const { lang } = useLang();
  const loc = useLocation();
  const [meta, setMeta] = useState(null);
  const [metaError, setMetaError] = useState(null);

  useEffect(() => {
    api.meta().then(setMeta).catch((e) => setMetaError(e));
  }, []);

  if (loc.pathname.startsWith("/officer")) {
    return (
      <MetaContext.Provider value={{ meta, metaError, refresh: () => api.meta().then(setMeta) }}>
        <Officer />
      </MetaContext.Provider>
    );
  }
  if (!lang) return <LanguagePick />;

  return (
    <MetaContext.Provider value={{ meta, metaError }}>
      <TopBar />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/area" element={<DistrictPick />} />
        <Route path="/map" element={<MapPick />} />
        <Route path="/field" element={<FieldReport />} />
        <Route path="*" element={<Home />} />
      </Routes>
    </MetaContext.Provider>
  );
}
