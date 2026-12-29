import { useEffect, useState } from "react";
import Session from "./Session";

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

  useEffect(() => {
    fetch(`/api/projects?page=${page}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [page, reload]);

  // Reload the picker on return, so a newly created Project shows up.
  if (open) return <Session project={open === "new" ? null : open} onBack={() => { setOpen(null); setPage(1); setData(null); setReload((n) => n + 1); }} />;
  if (error) return <p className="error">Could not load Projects: {error}</p>;
  if (!data) return <p>Loading…</p>;

  return (
    <main>
      <h1>Engineering Team</h1>
      <div className="grid">
        {data.include_new_project_card && (
          <button className="card new" onClick={() => setOpen("new")}>
            <h2>+ Create new project</h2>
          </button>
        )}
        {data.projects.map((p) => (
          <button className="card" key={p.id} onClick={() => setOpen(p)}>
            <h2>{p.title}</h2>
            <p>{p.description}</p>
            <small>{p.last_session ? `Last session: ${p.last_session}` : "\u00a0"}</small>
          </button>
        ))}
      </div>
      {(data.has_previous || data.has_next) && (
        <nav>
          {data.has_previous && <button onClick={() => setPage(data.page - 1)}>Previous</button>}
          <span>
            Page {data.page} of {data.pages}
          </span>
          {data.has_next && <button onClick={() => setPage(data.page + 1)}>Next</button>}
        </nav>
      )}
    </main>
  );
}
