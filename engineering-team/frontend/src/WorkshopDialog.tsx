import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import Markdown from "./Markdown";

// The Workshop Profile, read-only, in a modal over the current page (so a Session stays open).
export default function WorkshopDialog({ onClose }: { onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [text, setText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    ref.current?.showModal();
    fetch("/api/workshop").then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then((d) => setText(d.markdown)).catch((e) => setError(String(e)));
  }, []);
  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => e.target === ref.current && ref.current?.close()}
      aria-labelledby="workshop-title">
      <article className="workshop">
        <header>
          <button type="button" className="icon-button dialog-close" aria-label="Close" onClick={() => ref.current?.close()}>
            <X size={18} aria-hidden="true" />
          </button>
          <h2 id="workshop-title">Workshop Profile</h2>
          <small>Read-only. It changes only through a Change Set you approve, or when you edit <code>workshop.md</code> yourself.</small>
        </header>
        {error ? <p className="error">Could not load the Workshop Profile: {error}</p>
          : text === null ? <p aria-busy="true">Loading…</p>
          : <Markdown text={text || "_The Workshop Profile is empty._"} />}
      </article>
    </dialog>
  );
}
