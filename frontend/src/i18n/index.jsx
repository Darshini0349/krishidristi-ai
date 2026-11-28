import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { LANGS, STRINGS } from "./strings.js";
import "./more_strings.js";   // extra texts: field outline, place, farmland check, crop cross-check

const LangContext = createContext(null);
const KEY = "kd_lang";

function lookup(lang, path) {
  const get = (obj) => path.split(".").reduce((o, k) => (o == null ? o : o[k]), obj);
  return get(STRINGS[lang]) ?? get(STRINGS.en) ?? path;
}

function fill(text, params = {}) {
  return String(text).replace(/\{(\w+)\}/g, (_, k) =>
    params[k] === undefined ? "" : typeof params[k] === "number" ? params[k].toLocaleString("en-IN") : params[k]
  );
}

export function LangProvider({ children }) {
  const [lang, setLangState] = useState(() => {
    try { return localStorage.getItem(KEY) || null; } catch { return null; }
  });
  const [speaking, setSpeaking] = useState(false);

  const setLang = (l) => {
    setLangState(l);
    try { localStorage.setItem(KEY, l); } catch { /* storage unavailable */ }
  };

  useEffect(() => {
    if (lang) document.documentElement.lang = lang;
  }, [lang]);

  const t = useCallback((path, params) => fill(lookup(lang || "en", path), params), [lang]);

  const speak = useCallback((text) => {
    if (!("speechSynthesis" in window)) return false;
    const synth = window.speechSynthesis;
    synth.cancel();
    const code = LANGS.find((l) => l.code === (lang || "en"))?.speech || "en-IN";
    const u = new SpeechSynthesisUtterance(text);
    u.lang = code;
    const voice = synth.getVoices().find((v) => v.lang?.toLowerCase().startsWith(code.slice(0, 2).toLowerCase()));
    if (voice) u.voice = voice;
    u.rate = 0.9;
    u.onend = () => setSpeaking(false);
    u.onerror = () => setSpeaking(false);
    setSpeaking(true);
    synth.speak(u);
    return Boolean(voice);
  }, [lang]);

  const stopSpeaking = useCallback(() => {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setSpeaking(false);
  }, []);

  return (
    <LangContext.Provider value={{ lang, setLang, t, speak, stopSpeaking, speaking }}>
      {children}
    </LangContext.Provider>
  );
}

export const useLang = () => useContext(LangContext);