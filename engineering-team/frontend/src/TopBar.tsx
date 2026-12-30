import { useEffect, useRef, type ReactNode } from "react";
import { ChevronRight, Cpu, Wrench } from "lucide-react";
import IconButton from "./IconButton";
import ThemeButton from "./ThemeButton";

// The app's one top bar: a breadcrumb ("Engineering Team › Domino Stand", the first part going back to
// the picker), the current Session's date, page actions, then Workshop Profile and the theme.
export default function TopBar({ project, date, dateTitle, onHome, onWorkshop, actions }:
  { project?: string; date?: string; dateTitle?: string; onHome?: () => void; onWorkshop: () => void; actions?: ReactNode }) {
  // Its height, for what sticks below it (the Crew panel): it wraps on narrow windows.
  const bar = useRef<HTMLElement | null>(null);
  useEffect(() => {
    const el = bar.current;
    if (!el) return;
    const root = document.documentElement.style;
    const ro = new ResizeObserver(() => root.setProperty("--et-top-bar-height", `${el.offsetHeight}px`));
    ro.observe(el);
    return () => { ro.disconnect(); root.removeProperty("--et-top-bar-height"); };
  }, []);
  const home = (
    <>
      <span className="brand-mark" aria-hidden="true"><Cpu size={16} /></span>
      <span className="crumb-home-text">Engineering Team</span>
    </>
  );
  return (
    <header className="top-bar" ref={bar}>
      <nav aria-label="Breadcrumb" className="breadcrumb">
        {onHome
          ? <a href="/" className="crumb-home" aria-label="Engineering Team"
              onClick={(e) => { e.preventDefault(); onHome(); }}>{home}</a>
          : <span className="crumb-home" aria-current="page" aria-label="Engineering Team">{home}</span>}
        {project && (
          <>
            <ChevronRight size={14} aria-hidden="true" className="crumb-sep" />
            <span className="crumb-current" aria-current="page">{project}</span>
          </>
        )}
        {date && <span className="session-date" title={dateTitle}>Session · {date}</span>}
      </nav>
      <div className="top-actions">
        {actions}
        <IconButton label="Workshop Profile" onClick={onWorkshop}><Wrench size={18} aria-hidden="true" /></IconButton>
        <ThemeButton />
      </div>
    </header>
  );
}
