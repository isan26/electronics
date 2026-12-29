import { useState } from "react";
import { MODES, type Mode } from "./themes";

// Auto/light/dark picker; the choice is kept in localStorage ("et-mode") and applied before
// first paint by the inline script in index.html.
export default function ThemeMenu() {
  const [mode, setMode] = useState<Mode>(() => (localStorage.getItem("et-mode") as Mode) || "auto");

  function applyMode(m: Mode) {
    setMode(m);
    localStorage.setItem("et-mode", m);
    if (m === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = m;
  }

  return (
    <details className="dropdown theme-menu">
      <summary>Theme</summary>
      <ul dir="rtl">
        {MODES.map((m) => (
          <li key={m} dir="ltr"><label><input type="radio" name="mode" checked={mode === m} onChange={() => applyMode(m)} /> {m}</label></li>
        ))}
      </ul>
    </details>
  );
}
