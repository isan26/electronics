import { useEffect, useRef, useState } from "react";
import { Search, Wrench, X } from "lucide-react";
import Markdown from "./Markdown";

export type Item = { name: string; value: string; notes: string };
// inventory_error: why an inventory.csv that does not parse shows no Items (null when it parses).
type Profile = { markdown: string; inventory: Item[]; inventory_error: string | null };

// The Workshop Profile, read-only, in a modal over the current page (so a Session stays open): the
// Inventory as a searchable table, the preferences markdown below it, and a way to the Storekeeper.
export default function WorkshopDialog({ onClose, onStartWorkshopSession }: { onClose: () => void; onStartWorkshopSession: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  useEffect(() => {
    ref.current?.showModal();
    fetch("/api/workshop").then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then(setProfile).catch((e) => setError(String(e)));
  }, []);
  const q = query.trim().toLowerCase();
  const items = profile?.inventory ?? [];
  const shown = q ? items.filter((i) => [i.name, i.value, i.notes].some((f) => f.toLowerCase().includes(q))) : items;
  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => e.target === ref.current && ref.current?.close()}
      aria-labelledby="workshop-title">
      <article className="workshop">
        <header>
          <button type="button" className="icon-button dialog-close" aria-label="Close" onClick={() => ref.current?.close()}>
            <X size={18} aria-hidden="true" />
          </button>
          <h2 id="workshop-title">Workshop Profile</h2>
          <small>Read-only. It changes only through a Change Set you approve, or when you edit <code>inventory.csv</code> or <code>workshop.md</code> yourself.</small>
        </header>
        {error ? <p className="error">Could not load the Workshop Profile: {error}</p>
          : profile === null ? <p aria-busy="true">Loading…</p>
          : (
            <>
              <section className="inventory" aria-labelledby="inventory-title">
                <div className="inventory-head">
                  <h3 id="inventory-title">Inventory <span className="inventory-count">{items.length} {items.length === 1 ? "Item" : "Items"}</span></h3>
                  <button type="button" className="talk-storekeeper" onClick={onStartWorkshopSession}>
                    <Wrench size={15} aria-hidden="true" />Talk to the Storekeeper
                  </button>
                </div>
                {profile.inventory_error ? (
                  <p className="error">inventory.csv could not be read: {profile.inventory_error}</p>
                ) : items.length === 0 ? (
                  <p className="inventory-empty">The Inventory is empty. Talk to the Storekeeper: show it photos or
                    markings of the things you own, and it will propose the Items for you to approve.</p>
                ) : (
                  <>
                    <label className="inventory-search">
                      <Search size={15} aria-hidden="true" />
                      <input type="search" aria-label="Search the Inventory" placeholder="Search name, value or notes"
                        value={query} onChange={(e) => setQuery(e.target.value)} />
                    </label>
                    <div className="inventory-table">
                      <table>
                        <thead><tr><th scope="col">Name</th><th scope="col">Value</th><th scope="col">Notes</th></tr></thead>
                        <tbody>
                          {shown.map((i, n) => (
                            <tr key={n}><td>{i.name}</td><td>{i.value}</td><td>{i.notes}</td></tr>
                          ))}
                        </tbody>
                      </table>
                      {shown.length === 0 && <p className="inventory-none">No Items match “{query.trim()}”.</p>}
                    </div>
                  </>
                )}
              </section>
              <section className="preferences" aria-label="Preferences">
                <Markdown text={profile.markdown || "_The Workshop Profile's preferences are empty._"} />
              </section>
            </>
          )}
      </article>
    </dialog>
  );
}
