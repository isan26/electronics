import { useLayoutEffect, type ReactNode, type Ref, type RefObject } from "react";
import { ArrowUp, Lock, Paperclip, Square } from "lucide-react";

const MAX_LINES = 10;

// The message box at the bottom of the conversation: one rounded control with a text area that grows
// from one line to about ten, then scrolls; an attach button, the hint and a round send button that
// turns into Stop while the Crew works. `locked` replaces it with a note saying why it can't be used.
export default function MessageBox({ value, onChange, onSend, onStop, canSend, busy, stopping, locked,
  placeholder, inputRef, onAttach, onPaste, above, count }: {
  value: string;
  onChange: (text: string) => void;
  onSend: () => void;
  onStop: () => void;
  canSend: boolean; // something to send, and nothing holding it back
  busy: boolean; // a run is active: the send button is Stop
  stopping: boolean;
  locked: string | null; // why the box can't be used, or null
  placeholder: string;
  inputRef: RefObject<HTMLTextAreaElement | null>;
  onAttach?: () => void; // no handler yet: the attach button is a disabled placeholder
  onPaste?: (files: File[]) => void; // files pasted into the text area (e.g. a screenshot)
  above?: ReactNode; // shown above the text, inside the box (pending Attachments)
  count?: string; // shown before the keyboard hint (e.g. "3 of 10 Attachments")
}) {
  useLayoutEffect(() => {
    const t = inputRef.current;
    if (!t) return;
    const css = getComputedStyle(t);
    const pad = parseFloat(css.paddingTop) + parseFloat(css.paddingBottom);
    const max = parseFloat(css.lineHeight) * MAX_LINES + pad;
    t.style.height = "auto";
    t.style.height = `${Math.min(t.scrollHeight, max)}px`;
    t.style.overflowY = t.scrollHeight > max ? "auto" : "hidden";
  }, [value, locked, inputRef]);

  if (locked)
    return (
      <div className="message-box locked" role="status">
        <Lock size={16} aria-hidden="true" /> {locked}
      </div>
    );

  return (
    <form className="message-box" onSubmit={(e) => { e.preventDefault(); if (canSend) onSend(); }}>
      {above}
      <textarea ref={inputRef as Ref<HTMLTextAreaElement>} value={value} rows={1} placeholder={placeholder}
        aria-label={placeholder} onChange={(e) => onChange(e.target.value)}
        onPaste={(e) => {
          const files = [...e.clipboardData.files];
          if (!files.length || !onPaste) return; // plain text pastes as usual
          e.preventDefault();
          onPaste(files);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            if (canSend) onSend();
          }
        }} />
      <div className="message-box-row">
        <button type="button" className="attach" aria-label="Add Attachments" title="Add Attachments"
          onClick={onAttach} disabled={!onAttach}><Paperclip size={18} aria-hidden="true" /></button>
        <span className="hint">{count && `${count} · `}Enter to send · Shift+Enter for a new line</span>
        {busy
          ? <button type="button" className="send stop" aria-label="Stop" title="Stop" onClick={onStop}
              disabled={stopping} aria-busy={stopping}><Square size={13} fill="currentColor" aria-hidden="true" /></button>
          : <button type="submit" className="send" aria-label="Send" title="Send" disabled={!canSend}>
              <ArrowUp size={18} strokeWidth={2.4} aria-hidden="true" /></button>}
      </div>
    </form>
  );
}
