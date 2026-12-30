import { useEffect, useRef, useState } from "react";
import { FileText, Image as ImageIcon, X } from "lucide-react";
import Markdown from "./Markdown";
import { formatSize, type Attachment } from "./attachments";

// The kind tile: a red "PDF" tile, an image icon or a file icon.
export function KindIcon({ kind, big }: { kind: Attachment["kind"]; big?: boolean }) {
  if (kind === "pdf") return <span className="att-icon pdf" aria-hidden="true">PDF</span>;
  const Icon = kind === "image" ? ImageIcon : FileText;
  return <span className="att-icon" aria-hidden="true"><Icon size={big ? 15 : 13} /></span>;
}

// A pending Attachment in the message box: icon (a thumbnail for an uploaded image), name, size and
// a remove button; a spinner while it is being stored.
export function PendingChip({ name, size, kind, uploading, thumb, onRemove }:
  { name: string; size: number; kind: Attachment["kind"]; uploading: boolean; thumb?: string; onRemove: () => void }) {
  return (
    <span className={`att-chip pending${uploading ? " uploading" : ""}`} title={name}>
      {uploading ? <span className="att-icon" aria-busy="true" aria-label={`Attaching ${name}`} />
        : thumb ? <img className="att-icon att-mini-thumb" src={thumb} alt="" aria-hidden="true" />
        : <KindIcon kind={kind} />}
      <span className="att-name">{name}</span>
      <span className="att-size">{formatSize(size)}</span>
      <button type="button" className="att-remove" aria-label={`Remove ${name}`} title={`Remove ${name}`} onClick={onRemove}>
        <X size={14} aria-hidden="true" />
      </button>
    </span>
  );
}

// An Attachment of a sent message, opening the file: images as a thumbnail that opens full size in
// a dialog, PDFs in a new tab, text rendered in a dialog.
export function SentChip({ att, url }: { att: Attachment; url: string }) {
  const [viewing, setViewing] = useState(false);
  if (att.kind === "image")
    return (
      <>
        <a className="att-thumb" href={url} target="_blank" rel="noopener" title={`${att.name} · ${formatSize(att.size)}`}
          onClick={(e) => {
            if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return; // a new tab, as asked
            e.preventDefault();
            setViewing(true);
          }}>
          <img src={url} alt={att.name} loading="lazy" />
        </a>
        {viewing && <ImageViewer name={att.name} url={url} onClose={() => setViewing(false)} />}
      </>
    );
  const body = (
    <>
      <KindIcon kind={att.kind} big />
      <span className="att-text"><span className="att-name">{att.name}</span><span className="att-size">{formatSize(att.size)}</span></span>
    </>
  );
  if (att.kind === "pdf")
    return <a className="att-chip sent" href={url} target="_blank" rel="noopener" title={att.name}>{body}</a>;
  return (
    <>
      <button type="button" className="att-chip sent" title={att.name} onClick={() => setViewing(true)}>{body}</button>
      {viewing && <TextViewer name={att.name} url={url} onClose={() => setViewing(false)} />}
    </>
  );
}

// A sent message's Attachments, above its bubble.
export function SentAttachments({ attachments, url }: { attachments: Attachment[]; url: (id: string) => string }) {
  return (
    <div className="sent-attachments">
      {attachments.map((a) => <SentChip key={a.id} att={a} url={url(a.id)} />)}
    </div>
  );
}

// An image Attachment at full size (scaled down only to fit the window); click outside or Escape closes.
function ImageViewer({ name, url, onClose }: { name: string; url: string; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); }, []);
  return (
    <dialog ref={ref} className="image-viewer" onClose={onClose} aria-label={name}
      onClick={(e) => e.target !== e.currentTarget.querySelector("img") && ref.current?.close()}>
      <figure>
        <img src={url} alt={name} />
        <figcaption>
          <span>{name}</span>
          <a href={url} target="_blank" rel="noopener">Open in new tab</a>
          <button type="button" className="icon-button" aria-label="Close" onClick={() => ref.current?.close()}>
            <X size={18} aria-hidden="true" />
          </button>
        </figcaption>
      </figure>
    </dialog>
  );
}

// A text Attachment, rendered: Markdown as Markdown, everything else as plain text.
function TextViewer({ name, url, onClose }: { name: string; url: string; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [text, setText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    ref.current?.showModal();
    fetch(url).then((r) => (r.ok ? r.text() : Promise.reject(r.statusText)))
      .then(setText).catch((e) => setError(String(e)));
  }, [url]);
  const markdown = /\.(md|markdown)$/i.test(name);
  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => e.target === ref.current && ref.current?.close()}
      aria-label={name}>
      <article className="att-viewer">
        <header>
          <button type="button" className="icon-button dialog-close" aria-label="Close" onClick={() => ref.current?.close()}>
            <X size={18} aria-hidden="true" />
          </button>
          <h2>{name}</h2>
        </header>
        {error ? <p className="error">Could not open {name}: {error}</p>
          : text === null ? <p aria-busy="true">Loading…</p>
          : markdown ? <Markdown text={text} /> : <pre className="att-text-body">{text}</pre>}
      </article>
    </dialog>
  );
}
