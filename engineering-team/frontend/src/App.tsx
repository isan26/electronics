import { useEffect, useState } from "react";
import Markdown from "./Markdown";
import Session from "./Session";
import ThemeMenu from "./ThemeMenu";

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
  const [workshop, setWorkshop] = useState<string | null>(null);

  const showWorkshop = () =>
    fetch("/api/workshop")
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then((d) => setWorkshop(d.markdown))
      .catch((e) => setError(String(e)));

  useEffect(() => {
    fetch(`/api/projects?page=${page}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [page, reload]);

  // Reload the picker on return, so a newly created Project shows up.
  if (open) return <Session project={open === "new" ? null : open} onBack={() => { setOpen(null); setPage(1); setData(null); setReload((n) => n + 1); }} />;
  if (workshop !== null)
    return (
      <main className="container">
        <nav>
          <ul><li><button className="secondary" onClick={() => setWorkshop(null)}>← Projects</button></li></ul>
          <ul><li><ThemeMenu /></li></ul>
        </nav>
        <p><small>Read-only. It changes only through a Change Set you approve, or when you edit <code>workshop.md</code> yourself.</small></p>
        <article><Markdown text={workshop || "_The Workshop Profile is empty._"} /></article>
      </main>
    );
  if (error) return <main className="container"><p className="error">Could not load Projects: {error}</p></main>;
  if (!data) return <main className="container" aria-busy="true">Loading…</main>;

  return (
    <main className="container">
      <nav>
        <ul><li><h1>Engineering Team</h1></li></ul>
        <ul>
          <li><a href="#" onClick={(e) => { e.preventDefault(); showWorkshop(); }}>Workshop Profile</a></li>
          <li><ThemeMenu /></li>
        </ul>
      </nav>
      <div className="grid-cards">
        {data.include_new_project_card && (
          <article className="card new" tabIndex={0} onClick={() => setOpen("new")}
            onKeyDown={(e) => e.key === "Enter" && setOpen("new")}>
            <h2>+ Create new project</h2>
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
          <span>
            Page {data.page} of {data.pages}
          </span>
          {data.has_next && <button className="secondary" onClick={() => setPage(data.page + 1)}>Next</button>}
        </nav>
      )}
    </main>
  );
}
