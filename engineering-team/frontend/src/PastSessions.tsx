import { useEffect, useRef, useState } from "react";
import { History } from "lucide-react";
import IconButton from "./IconButton";

export type Summary = { id: string; project_id: string | null; created: string; title: string | null; active: boolean; read_only: boolean;
  workshop?: boolean };

// The Past Sessions icon button and its menu; Escape or a click outside closes it.
// `heading` names the group (e.g. "Workshop", for Workshop Sessions).
export default function PastSessions({ sessions, current, onPick, heading }:
  { sessions: Summary[]; current?: string; onPick: (id: string) => void; heading?: string }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (e: Event) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !box.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", close);
    document.addEventListener("mousedown", close);
    return () => { document.removeEventListener("keydown", close); document.removeEventListener("mousedown", close); };
  }, [open]);
  return (
    <div className="menu" ref={box}>
      <IconButton label="Past Sessions" aria-haspopup="true" aria-expanded={open} onClick={() => setOpen(!open)}>
        <History size={18} aria-hidden="true" />
      </IconButton>
      {open && (
        <ul className="menu-list">
          {heading && <li className="menu-heading" role="presentation">{heading}</li>}
          {sessions.length === 0 && <li className="menu-empty">No Sessions yet</li>}
          {sessions.map((x) => (
            <li key={x.id}>
              <button type="button" aria-current={x.id === current ? "true" : undefined}
                onClick={() => { setOpen(false); onPick(x.id); }} autoFocus={x.id === current}>
                <span className="menu-date">{x.created.slice(0, 10)}</span>
                <span className="menu-title">{x.title ?? "(empty)"}</span>
                {x.active && !x.workshop && <span className="menu-tag">active</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
