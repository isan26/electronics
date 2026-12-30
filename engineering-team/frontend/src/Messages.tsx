import type { ReactNode } from "react";
import { Users } from "lucide-react";
import Markdown from "./Markdown";
import { Badge } from "./CardFrame";
import { QaBadge } from "./ChangeSetCard";
import { splitVerdict } from "./qa";

// "15:07" in the browser's locale; nothing for messages saved before times were kept.
function clock(at?: string): string | null {
  if (!at) return null;
  const d = new Date(at);
  return Number.isNaN(d.getTime()) ? null : d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

// The user's message: a subtle right-aligned bubble.
export function UserMessage({ text }: { text: string }) {
  return (
    <div className="msg-user">
      <div className="msg user">{text}</div>
    </div>
  );
}

// A Lead reply: full-width, unboxed markdown under a small "Lead · time" label, with the QA
// verdict line (if QA ran) shown as a badge under it. `extra` goes at the end of the label line.
export function LeadReply({ text, at, stopped, extra }:
  { text: string; at?: string; stopped?: boolean; extra?: ReactNode }) {
  const { body, verdict } = splitVerdict(text);
  const time = clock(at);
  return (
    <div className={`msg assistant${stopped ? " stopped" : ""}`}>
      <span className="lead-avatar" aria-hidden="true"><Users size={16} /></span>
      <div className="lead-content">
        <div className="lead-meta">
          <strong>Lead</strong>
          {time && <> · <time dateTime={at}>{time}</time></>}
          {extra}
        </div>
        <Markdown text={body} />
        {(verdict || stopped) && (
          <div className="lead-badges">
            {verdict && <QaBadge verdict={verdict} note="report in the Crew panel" />}
            {stopped && <Badge tone="error">Stopped</Badge>}
          </div>
        )}
      </div>
    </div>
  );
}
