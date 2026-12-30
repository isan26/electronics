import { Plus, Trash2, Wrench } from "lucide-react";
import IconButton from "./IconButton";
import type { Summary } from "./PastSessions";

export type Project = { id: string; title: string; description: string; last_session: string | null };
export type CatalogPage = {
  page: number;
  pages: number;
  total: number;
  include_new_project_card: boolean;
  has_previous: boolean;
  has_next: boolean;
  projects: Project[];
};

// The Project picker: a "Projects" heading, equal-height cards (on page 1, the first starts a new
// Project and the second a Workshop Session with the Storekeeper), Previous/Next pagination, and the
// "Workshop" group of past Workshop Sessions. The cards are buttons, so Tab, Enter and Space work.
export default function ProjectPicker({ data, error, onOpen, onPage, workshop, onResume, onDelete }:
  { data: CatalogPage | null; error: string | null; onOpen: (p: Project | "new" | "workshop") => void; onPage: (n: number) => void;
    workshop: Summary[]; onResume: (id: string) => void; onDelete: (s: Summary) => void }) {
  return (
    <main className="container page picker">
      <div className="picker-head">
        <div>
          <h1 className="page-title">Projects</h1>
          <p className="picker-lead">Pick a Project to work on with the Crew, or start a new one.</p>
        </div>
        {data && <span className="picker-count">{data.total} {data.total === 1 ? "Project" : "Projects"}</span>}
      </div>
      {error ? <p className="error">Could not load Projects: {error}</p>
        : !data ? <p aria-busy="true">Loading…</p>
        : (
          <>
            <ul className="project-grid" role="list">
              {data.include_new_project_card && (
                <li>
                  <button type="button" className="project-card new-project" onClick={() => onOpen("new")}>
                    <span className="new-project-icon" aria-hidden="true"><Plus size={20} strokeWidth={2.2} /></span>
                    <span className="new-project-title">New project</span>
                    <span className="new-project-note">Describe a device to the Crew</span>
                  </button>
                </li>
              )}
              {data.include_new_project_card && (
                <li>
                  <button type="button" className="project-card workshop-session" onClick={() => onOpen("workshop")}>
                    <span className="new-project-icon" aria-hidden="true"><Wrench size={19} strokeWidth={2.2} /></span>
                    <span className="new-project-title">Talk to the Storekeeper</span>
                    <span className="new-project-note">Add the things you own to the Inventory</span>
                  </button>
                </li>
              )}
              {data.projects.map((p) => (
                <li key={p.id}>
                  <button type="button" className="project-card" onClick={() => onOpen(p)}>
                    <span className="project-title">{p.title}</span>
                    <span className="project-desc" title={p.description || undefined}>{p.description}</span>
                    <span className="project-meta">
                      <span className="project-folder">{p.id}/</span>
                      <span className="project-last" title={p.last_session ?? undefined}>
                        {p.last_session ? `Last Session ${dayMonth(p.last_session)}` : "No Sessions yet"}
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
            {data.pages > 1 && (
              <nav className="pager" aria-label="Pages">
                <button type="button" className="pager-button" disabled={!data.has_previous}
                  onClick={() => onPage(data.page - 1)}>Previous</button>
                <span aria-live="polite">Page {data.page} of {data.pages}</span>
                <button type="button" className="pager-button" disabled={!data.has_next}
                  onClick={() => onPage(data.page + 1)}>Next</button>
              </nav>
            )}
          </>
        )}
      {workshop.length > 0 && (
        <section className="workshop-group" aria-labelledby="workshop-group-title">
          <h2 id="workshop-group-title">Workshop</h2>
          <ul className="workshop-list">
            {workshop.map((s) => (
              <li key={s.id}>
                <button type="button" className="workshop-resume" onClick={() => onResume(s.id)}>
                  <span className="menu-date">{s.created.slice(0, 10)}</span>
                  <span className="menu-title">{s.title ?? "(empty)"}</span>
                </button>
                <IconButton label="Delete" onClick={() => onDelete(s)}><Trash2 size={16} aria-hidden="true" /></IconButton>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}

// "29 Dec" (browser locale) for a "YYYY-MM-DD" date this year, "29 Dec 2025" otherwise. The date is read
// as a local calendar day, not UTC midnight, so it never shifts by a day.
function dayMonth(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  if (!y || !m || !d) return iso;
  const date = new Date(y, m - 1, d);
  const year = y === new Date().getFullYear() ? undefined : "numeric";
  return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year });
}
