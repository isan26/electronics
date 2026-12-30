import { Users, Wrench } from "lucide-react";

const ATTACH = "Attach sketches, photos or datasheets and the Crew will use them.";
const NEW_PROJECT = [
  "A USB-C powered LED desk lamp with a dimmer",
  "An ESP32 plant-moisture sensor with a case",
  "A wall bracket for my soldering station",
];
const WORKSHOP = [
  "Identify this SMD component: SOT-23, marked 1AM",
  "What op-amps do I have?",
  "I've used up all my 100nF capacitors",
];
const EXISTING_PROJECT = [
  "Review the Project and list what's missing before I build it",
  "Check the wiring against the parts list",
  "Update the README with build and flashing steps",
];

// The greeting of an empty Session, with example prompts. Picking one puts it in the message box
// (through onPick) without sending it.
// `workshop`: a Workshop Session, with the Storekeeper.
export default function Welcome({ project, workshop, onPick, disabled }:
  { project: string | null; workshop?: boolean; onPick: (prompt: string) => void; disabled?: boolean }) {
  const prompts = workshop ? WORKSHOP : project ? EXISTING_PROJECT : NEW_PROJECT;
  return (
    <div className="welcome">
      <div className="welcome-icon">{workshop ? <Wrench size={24} aria-hidden="true" /> : <Users size={24} aria-hidden="true" />}</div>
      <h1>{workshop ? "What's in the drawer?" : project ? `What's next for ${project}?` : "What do you want to build?"}</h1>
      <p>{workshop
        ? "Show the Storekeeper photos of the things you own or type their markings. It identifies them and proposes Inventory changes for you to approve. It can also tell you what you have."
        : project
        ? `Ask the Lead for a change, a check or a new part. ${ATTACH}`
        : `Describe the device. ${ATTACH}`}</p>
      <div className="welcome-prompts">
        {prompts.map((t) => (
          <button key={t} type="button" className="prompt" disabled={disabled} onClick={() => onPick(t)}>{t}</button>
        ))}
      </div>
    </div>
  );
}
