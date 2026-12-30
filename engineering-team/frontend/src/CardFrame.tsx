import type { ReactNode } from "react";

// The card style shared by the Session's Question and Change Set cards: a header with an icon, a
// title, optional muted meta text and a status on the right; a body; and an optional footer whose
// buttons sit on the right (a `.card-note` child is pushed to the left).
export default function CardFrame({ icon, title, meta, status, footer, label, className, children }: {
  icon: ReactNode; title: ReactNode; meta?: ReactNode; status?: ReactNode; footer?: ReactNode;
  label: string; className?: string; children: ReactNode;
}) {
  return (
    <section className={`card-frame${className ? ` ${className}` : ""}`} aria-label={label}>
      <div className="card-head">
        <span className="card-icon" aria-hidden="true">{icon}</span>
        <strong className="card-title">{title}</strong>
        {meta && <span className="card-meta">{meta}</span>}
        {status && <span className="card-status">{status}</span>}
      </div>
      <div className="card-body">{children}</div>
      {footer && <div className="card-foot">{footer}</div>}
    </section>
  );
}

// A small pill: QA verdicts, verification checks and card states.
export function Badge({ tone, icon, title, children }:
  { tone: "ok" | "error" | "warn" | "neutral"; icon?: ReactNode; title?: string; children: ReactNode }) {
  return <span className={`badge ${tone}`} title={title}>{icon}{children}</span>;
}
