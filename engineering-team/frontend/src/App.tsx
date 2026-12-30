import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import Session from "./Session";
import TopBar from "./TopBar";
import WorkshopDialog from "./WorkshopDialog";

type Project = { id: string; title: string; description: string; last_session: string | null };
type Page = {
  page: number;
  pages: number;
  include_new_project_card: boolean;
  has_previous: boolean;
  has_next: boolean;
  projects: Project[];
};

export default function App() {
  const [page, setPage] = useState(1);
  const [reload, setReload] = useState(0);
  const [data, setData] = useState<Page | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<Project | "new" | null>(null);
  const [workshop, setWorkshop] = useState(false);

  useEffect(() => {
    fetch(`/api/projects?page=${page}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [page, reload]);

  const dialog = workshop && <WorkshopDialog onClose={() => setWorkshop(false)} />;
  // Reload the picker on return, so a newly created Project shows up.
  if (open)
    return (
      <>
        <Session project={open === "new" ? null : open} onWorkshop={() => setWorkshop(true)}
          onBack={() => { setOpen(null); setPage(1); setData(null); setReload((n) => n + 1); }} />
        {dialog}
      </>
    );

  return (
    <>
      <TopBar onWorkshop={() => setWorkshop(true)} />
      <main className="container page">
        <h1 className="page-title">Projects</h1>
        {error ? <p className="error">Could not load Projects: {error}</p>
          : !data ? <p aria-busy="true">Loading…</p>
          : (
            <>
              <div className="grid-cards">
                {data.include_new_project_card && (
                  <article className="card new" tabIndex={0} onClick={() => setOpen("new")}
                    onKeyDown={(e) => e.key === "Enter" && setOpen("new")}>
                    <h2><Plus size={18} aria-hidden="true" /> Create new project</h2>
                  </article>
                )}
                {data.projects.map((p) => (
                  <article className="card" key={p.id} tabIndex={0} onClick={() => setOpen(p)}
                    onKeyDown={(e) => e.key === "Enter" && setOpen(p)}>
                    <h2>{p.title}</h2>
                    <p>{p.description}</p>
                    <small>{p.last_session ? `Last session: ${p.last_session}` : "\u00a0"}</small>
                  </article>
                ))}
              </div>
              {(data.has_previous || data.has_next) && (
                <nav className="pager">
                  {data.has_previous && <button className="secondary" onClick={() => setPage(data.page - 1)}>Previous</button>}
                  <span>Page {data.page} of {data.pages}</span>
                  {data.has_next && <button className="secondary" onClick={() => setPage(data.page + 1)}>Next</button>}
                </nav>
              )}
            </>
          )}
      </main>
      {dialog}
    </>
  );
}
