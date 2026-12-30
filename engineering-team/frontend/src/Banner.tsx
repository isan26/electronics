import { useEffect, useState, type ReactNode } from "react";
import { Info, TriangleAlert, X } from "lucide-react";

const SETUP = "https://github.com/isan26/electronics/blob/main/engineering-team/README.md";

// A slim strip under the top bar: icon, short message, optional link and dismiss button.
export function Banner({ tone = "warn", children, link, onDismiss, title }:
  { tone?: "warn" | "info"; children: ReactNode; link?: { href: string; text: string };
    onDismiss?: () => void; title?: string }) {
  const Icon = tone === "warn" ? TriangleAlert : Info;
  return (
    <div className={`banner ${tone}`} role="status" title={title}>
      <Icon size={15} aria-hidden="true" className="banner-icon" />
      <span className="banner-text">{children}</span>
      {link && <a href={link.href} target="_blank" rel="noreferrer">{link.text}</a>}
      {onDismiss && (
        <button type="button" className="banner-dismiss" aria-label="Dismiss" onClick={onDismiss}>
          <X size={14} aria-hidden="true" />
        </button>
      )}
    </div>
  );
}

type Status = { available: boolean; message: string };
const TOOLS = {
  cad: { url: "/api/cad/status", name: "FreeCAD not connected.", note: "The Mechanical Specialist works without CAD tools.",
    setup: `${SETUP}#freecad-mechanical-parts` },
  kicad: { url: "/api/kicad/status", name: "KiCad not available.", note: "The PCB Specialist works without KiCad tools.",
    setup: `${SETUP}#kicad-schematics-and-pcbs` },
  files: { url: "/api/attachments/status", name: "The Crew can't see PDFs or images.",
    note: "File processing isn't installed: PDFs are passed as extracted text, images by name only.",
    setup: `${SETUP}#native-files` },
} as const;
const POLL_MS = 30_000;

// The FreeCAD, KiCad or file-processing warning. Its status is polled, so a dismissed strip comes back only when
// the status changes (or on reload: dismissal lives in component state).
export function ToolBanner({ tool }: { tool: keyof typeof TOOLS }) {
  const t = TOOLS[tool];
  const [status, setStatus] = useState<Status | null>(null);
  const [dismissed, setDismissed] = useState<string | null>(null);
  useEffect(() => {
    const load = () => fetch(t.url).then((r) => (r.ok ? r.json() : null)).then((s) => s && setStatus(s)).catch(() => {});
    load();
    const id = setInterval(load, POLL_MS);
    return () => clearInterval(id);
  }, [t.url]);
  if (!status || status.available) return null;
  const key = `${status.available}:${status.message}`;
  if (dismissed === key) return null;
  return (
    <Banner title={status.message} link={{ href: t.setup, text: "Setup guide" }} onDismiss={() => setDismissed(key)}>
      <strong>{t.name}</strong> {t.note}
    </Banner>
  );
}
