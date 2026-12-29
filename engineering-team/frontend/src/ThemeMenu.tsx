import { useState } from "react";
import { COLOURS, MODES, type Mode } from "./themes";

// Light/dark/auto and Pico colour theme picker; the choice is kept in localStorage and
// applied before first paint by the inline script in index.html.
export default function ThemeMenu() {
  const [mode, setMode] = useState<Mode>(() => (localStorage.getItem("et-mode") as Mode) || "auto");
  const [colour, setColour] = useState(() => localStorage.getItem("et-colour") || "azure");

  function applyMode(m: Mode) {
    setMode(m);
    localStorage.setItem("et-mode", m);
    if (m === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = m;
  }
  function applyColour(c: string) {
    setColour(c);
    localStorage.setItem("et-colour", c);
    const link = document.getElementById("pico-theme") as HTMLLinkElement | null;
    if (link) link.href = `/pico/${c}.css`;
  }

  return (
    <details className="dropdown theme-menu">
      <summary>Theme</summary>
      <ul dir="rtl">
        {MODES.map((m) => (
          <li key={m} dir="ltr"><label><input type="radio" name="mode" checked={mode === m} onChange={() => applyMode(m)} /> {m}</label></li>
        ))}
        <li dir="ltr"><hr /></li>
        {COLOURS.map((c) => (
          <li key={c} dir="ltr"><label><input type="radio" name="colour" checked={colour === c} onChange={() => applyColour(c)} /> {c}</label></li>
        ))}
      </ul>
    </details>
  );
}
