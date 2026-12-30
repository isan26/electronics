// Attachments on the client: the record the server returns, the client-side checks (the server
// checks again) and storing one. See engineering_team/attachments.py for the server side, which keeps
// the same limits and extensions (tests/test_attachments.py checks the extensions match).

export type Attachment = { id: string; name: string; media_type: string; size: number; kind: "text" | "pdf" | "image" };

// One chip in the message box: being stored (no record yet) or stored.
export type Pending = { key: string; name: string; size: number; kind: Attachment["kind"]; record?: Attachment; thumb?: string };

export const MAX_PER_MESSAGE = 10;
export const MAX_BYTES = 20 * 1024 * 1024;
const TEXT = [".md", ".markdown", ".txt", ".csv", ".tsv", ".json", ".yaml", ".yml", ".ino", ".c", ".h", ".cpp",
  ".hpp", ".cc", ".py", ".kicad_sch", ".kicad_pcb", ".kicad_pro", ".kicad_sym", ".kicad_mod", ".kicad_dru",
  ".net", ".cir", ".sp", ".spice"];
const IMAGE = [".png", ".jpg", ".jpeg", ".webp", ".gif"];
// For the file picker; drag-and-drop is checked with kindOf.
export const ACCEPT = [...TEXT, ".pdf", ...IMAGE].join(",");

export function kindOf(name: string): Attachment["kind"] | null {
  const dot = name.lastIndexOf(".");
  const ext = dot < 0 ? "" : name.slice(dot).toLowerCase();
  return ext === ".pdf" ? "pdf" : IMAGE.includes(ext) ? "image" : TEXT.includes(ext) ? "text" : null;
}

// Why a file can't be attached (naming it), or null. `count` is how many are attached already.
export function refusal(file: File, count: number): string | null {
  if (count >= MAX_PER_MESSAGE) return `“${file.name}” wasn't attached: a message can have at most ${MAX_PER_MESSAGE} Attachments.`;
  if (!kindOf(file.name))
    return `“${file.name}” can't be attached: only text and code files, PDFs and images (PNG, JPEG, WebP, GIF) are accepted.`;
  if (file.size > MAX_BYTES) return `“${file.name}” is over 20 MB, the limit for one Attachment.`;
  return null;
}

// A pasted image's name: browsers call every clipboard image "image.png", so name it by the time.
export function pastedName(file: File, at = new Date()): string {
  if (file.name && file.name !== "image.png" && kindOf(file.name)) return file.name;
  const ext = { "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp" }[file.type] ?? ".png";
  const p = (n: number) => String(n).padStart(2, "0");
  return `pasted-${at.getFullYear()}-${p(at.getMonth() + 1)}-${p(at.getDate())}-${p(at.getHours())}${p(at.getMinutes())}${p(at.getSeconds())}${ext}`;
}

export function formatSize(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${Math.round(n / 1024)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}

export const attachmentUrl = (sessionId: string, id: string) =>
  `/api/sessions/${encodeURIComponent(sessionId)}/attachments/${encodeURIComponent(id)}`;

// Store one file as an Attachment of the Session; rejects with the server's message.
export async function upload(sessionId: string, file: File): Promise<Attachment> {
  const body = new FormData();
  body.append("file", file, file.name);
  const r = await fetch(`/api/sessions/${encodeURIComponent(sessionId)}/attachments`, { method: "POST", body });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `“${file.name}” could not be attached.`);
  return r.json();
}
