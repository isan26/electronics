import { Plus } from "lucide-react";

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

// The Project picker: a "Projects" heading, equal-height cards (the first one, on page 1, starts a new
// Project) and Previous/Next pagination. The cards are buttons, so Tab, Enter and Space work.
export default function ProjectPicker({ data, error, onOpen, onPage }:
  { data: CatalogPage | null; error: string | null; onOpen: (p: Project | "new") => void; onPage: (n: number) => void }) {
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
