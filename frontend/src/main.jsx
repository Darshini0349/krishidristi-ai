import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import "@fontsource/baloo-2/500.css";
import "@fontsource/baloo-2/700.css";
import "@fontsource/baloo-tamma-2/500.css";
import "@fontsource/baloo-tamma-2/700.css";
import "@fontsource/baloo-tammudu-2/500.css";
import "@fontsource/baloo-tammudu-2/700.css";
import "@fontsource/baloo-thambi-2/500.css";
import "@fontsource/baloo-thambi-2/700.css";
import "leaflet/dist/leaflet.css";
import "./styles.css";
import App from "./App.jsx";
import { LangProvider } from "./i18n/index.jsx";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <LangProvider>
        <App />
      </LangProvider>
    </BrowserRouter>
  </React.StrictMode>
);

// Lets the app be installed on a phone ("Add to Home screen") and packaged as an Android app.
if ("serviceWorker" in navigator && import.meta.env.PROD) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => { }));
}