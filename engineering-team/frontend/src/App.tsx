import { useEffect, useState } from "react";
import ProjectPicker, { type CatalogPage, type Project } from "./ProjectPicker";
import Session, { SESSION_HASH } from "./Session";
import TopBar from "./TopBar";
import WorkshopDialog from "./WorkshopDialog";

type Opened = Project | "new" | { resume: string };

export default function App() {
  const [page, setPage] = useState(1);
  const [reload, setReload] = useState(0);
  const [data, setData] = useState<CatalogPage | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The open Session: a Project's, a new Draft, or the one the address names (after a refresh).
  const [open, setOpen] = useState<Opened | null>(() => {
    const m = SESSION_HASH.exec(location.hash);
    return m ? { resume: m[1] } : null;
  });
  const [workshop, setWorkshop] = useState(false);

  useEffect(() => {
    fetch(`/api/projects?page=${page}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [page, reload]);

  const back = () => { setOpen(null); setPage(1); setData(null); setReload((n) => n + 1); };
  // The browser's Back from a Session returns to the picker.
  useEffect(() => {
    const onPop = () => { if (!SESSION_HASH.test(location.hash)) back(); };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const dialog = workshop && <WorkshopDialog onClose={() => setWorkshop(false)} />;
  // Reload the picker on return, so a newly created Project shows up.
  if (open) {
    const resume = typeof open === "object" && "resume" in open ? open.resume : undefined;
    return (
      <>
        <Session key={resume ?? (open === "new" ? "new" : (open as Project).id)} resume={resume}
          project={open === "new" || resume ? null : (open as Project)} onWorkshop={() => setWorkshop(true)}
          onBack={() => { if (SESSION_HASH.test(location.hash)) history.pushState(null, "", location.pathname + location.search); back(); }} />
        {dialog}
      </>
    );
  }

  return (
    <>
      <TopBar onWorkshop={() => setWorkshop(true)} />
      <ProjectPicker data={data} error={error} onOpen={setOpen}
        onPage={(n) => { setPage(n); window.scrollTo(0, 0); }} />
      {dialog}
    </>
  );
}
