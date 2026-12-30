// Light/dark choice of the theme button; "auto" follows the system preference. The mode is kept in
// localStorage ("et-mode") and applied before first paint by the inline script in index.html.
export const MODES = ["auto", "light", "dark"] as const;
export type Mode = (typeof MODES)[number];
export const MODE_KEY = "et-mode";

export function storedMode(): Mode {
  const m = localStorage.getItem(MODE_KEY);
  return m === "light" || m === "dark" ? m : "auto";
}

export function applyMode(m: Mode) {
  localStorage.setItem(MODE_KEY, m);
  if (m === "auto") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = m;
}

export const nextMode = (m: Mode): Mode => MODES[(MODES.indexOf(m) + 1) % MODES.length];
