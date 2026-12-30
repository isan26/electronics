import { useEffect, useState } from "react";
import ProjectPicker, { type CatalogPage, type Project } from "./ProjectPicker";
import Session, { SESSION_HASH } from "./Session";
import type { Summary } from "./PastSessions";
import TopBar from "./TopBar";
import WorkshopDialog from "./WorkshopDialog";

// A Project's Session, a new Draft, a new Workshop Session (n tells a second one apart), or a Session by id.
type Opened = Project | "new" | { workshop: number } | { resume: string };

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
  const [profileShown, setProfileShown] = useState(false); // the Workshop Profile dialog
  const [workshopSessions, setWorkshopSessions] = useState<Summary[]>([]);
  const [newWorkshopCount, setNewWorkshopCount] = useState(0); // each new Workshop Session gets its own page

  useEffect(() => {
    fetch(`/api/projects?page=${page}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [page, reload]);
  useEffect(() => {
    fetch("/api/workshop/sessions").then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then((d) => setWorkshopSessions(d.sessions)).catch(() => {});
  }, [reload]);

  // A new Workshop Session (from the picker or the wrench dialog, which closes).
  const startWorkshopSession = () => {
    setProfileShown(false);
    const n = newWorkshopCount + 1;
    setNewWorkshopCount(n);
    setOpen({ workshop: n });
  };
  const resumeSession = (id: string) => setOpen({ resume: id });
  const deleteWorkshopSession = (s: Summary) => {
    if (!confirm(`Delete the Workshop Session "${s.title ?? "(empty)"}" and its Attachments?`)) return;
    fetch(`/api/sessions/${encodeURIComponent(s.id)}`, { method: "DELETE" })
      .then((r) => (r.ok ? setReload((n) => n + 1) : Promise.reject(r.statusText)))
      .catch((e) => alert(`Could not delete the Workshop Session: ${e}`));
  };

  const back = () => { setOpen(null); setPage(1); setData(null); setReload((n) => n + 1); };
  // The browser's Back from a Session returns to the picker.
  useEffect(() => {
    const onPop = () => { if (!SESSION_HASH.test(location.hash)) back(); };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const dialog = profileShown && <WorkshopDialog onClose={() => setProfileShown(false)} onStartWorkshopSession={startWorkshopSession} />;
  // Reload the picker on return, so a newly created Project shows up.
  if (open) {
    const resume = typeof open === "object" && "resume" in open ? open.resume : undefined;
    const fresh = typeof open === "object" && "workshop" in open ? open.workshop : undefined;
    const project = open === "new" || resume || fresh ? null : (open as Project);
    return (
      <>
        <Session key={resume ?? (fresh ? `workshop-${fresh}` : project?.id ?? "new")} resume={resume}
          workshop={!!fresh} project={project} onWorkshop={() => setProfileShown(true)}
          onBack={() => { if (SESSION_HASH.test(location.hash)) history.pushState(null, "", location.pathname + location.search); back(); }} />
        {dialog}
      </>
    );
  }

  return (
    <>
      <TopBar onWorkshop={() => setProfileShown(true)} />
      <ProjectPicker data={data} error={error} onOpen={(p) => (p === "workshop" ? startWorkshopSession() : setOpen(p))}
        workshop={workshopSessions} onResume={resumeSession} onDelete={deleteWorkshopSession}
        onPage={(n) => { setPage(n); window.scrollTo(0, 0); }} />
      {dialog}
    </>
  );
}
