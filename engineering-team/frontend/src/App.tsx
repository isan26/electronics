import { useEffect, useState } from "react";
import ProjectPicker, { type CatalogPage, type Project } from "./ProjectPicker";
import Session from "./Session";
import TopBar from "./TopBar";
import WorkshopDialog from "./WorkshopDialog";

export default function App() {
  const [page, setPage] = useState(1);
  const [reload, setReload] = useState(0);
  const [data, setData] = useState<CatalogPage | null>(null);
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
      <ProjectPicker data={data} error={error} onOpen={setOpen}
        onPage={(n) => { setPage(n); window.scrollTo(0, 0); }} />
      {dialog}
    </>
  );
}
