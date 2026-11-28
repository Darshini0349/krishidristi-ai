import { useLang } from "../i18n/index.jsx";
import { LANGS, STRINGS } from "../i18n/strings.js";

export default function LanguagePick() {
  const { setLang } = useLang();
  return (
    <main className="lang-page">
      <div className="lang-hero" aria-hidden="true">🌾</div>
      <h1 className="lang-title">KrishiDrishti</h1>
      <p className="lang-names" aria-hidden="true">
        {["kn", "hi", "te", "ta"].map((c) => <span key={c} lang={c}>{STRINGS[c].ui.app_name}</span>)}
      </p>
      <ul className="lang-prompts" aria-hidden="true">
        {LANGS.map((l) => <li key={l.code}>{STRINGS[l.code].ui.choose_language}</li>)}
      </ul>
      <div className="lang-grid" role="list">
        {LANGS.map((l) => (
          <button key={l.code} role="listitem" className="lang-tile" lang={l.code} onClick={() => setLang(l.code)}>
            {l.name}
          </button>
        ))}
      </div>
    </main>
  );
}
