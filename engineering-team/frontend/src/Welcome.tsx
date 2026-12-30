import { Users } from "lucide-react";

const NEW_PROJECT = [
  "A USB-C powered LED desk lamp with a dimmer",
  "An ESP32 plant-moisture sensor with a case",
  "A wall bracket for my soldering station",
];
const EXISTING_PROJECT = [
  "Review the Project and list what's missing before I build it",
  "Check the wiring against the parts list",
  "Update the README with build and flashing steps",
];

// The greeting of an empty Session, with example prompts. Picking one puts it in the message box
// (through onPick) without sending it.
export default function Welcome({ project, onPick, disabled }:
  { project: string | null; onPick: (prompt: string) => void; disabled?: boolean }) {
  const prompts = project ? EXISTING_PROJECT : NEW_PROJECT;
  return (
    <div className="welcome">
      <div className="welcome-icon"><Users size={24} aria-hidden="true" /></div>
      <h1>{project ? `What's next for ${project}?` : "What do you want to build?"}</h1>
      <p>{project
        ? "Ask the Lead for a change, a check or a new part. It plans the work with the Specialists."
        : "Describe the device. The Lead plans it with the Specialists and proposes the new Project."}</p>
      <div className="welcome-prompts">
        {prompts.map((t) => (
          <button key={t} type="button" className="prompt" disabled={disabled} onClick={() => onPick(t)}>{t}</button>
        ))}
      </div>
    </div>
  );
}
