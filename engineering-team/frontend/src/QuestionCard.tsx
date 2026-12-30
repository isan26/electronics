import { CircleCheck, CircleHelp } from "lucide-react";
import CardFrame from "./CardFrame";

// A Question the Lead or a Specialist raised instead of guessing; default is null when there is none.
export type Question = { number: number; text: string; asked_by: string; default: string | null };

// The Questions of one reply, numbered, with who asked and the suggested default.
// Answered once the user has sent a message after it (by typing, or with the button).
// While a Change Set is open the message box is locked (sending would discard it), so the card
// says to decide on the Change Set first; the Questions stay open after the decision.
export default function QuestionCard({ questions, answered, changeSetOpen, disabled, onDefaults }:
  { questions: Question[]; answered: boolean; changeSetOpen: boolean; disabled: boolean; onDefaults: () => void }) {
  const allDefaults = questions.every((q) => q.default);
  const n = questions.length;
  return (
    <CardFrame label="Questions" className={`questions${answered ? " answered" : ""}`}
      icon={answered ? <CircleCheck size={17} /> : <CircleHelp size={17} />}
      title={`${n} ${n === 1 ? "Question" : "Questions"}`}
      status={answered ? "Answered" : "Waiting for your answer"}
      footer={!answered && (
        <>
          {changeSetOpen
            ? <span className="card-note decide-first"><strong>First approve or reject the Change Set below</strong>, then
                answer in the message box, by number. These Questions stay open until you answer.</span>
            : <span className="card-note">Answer in the message box, by number, or</span>}
          <button type="button" className="secondary outline" disabled={disabled || !allDefaults} onClick={onDefaults}
            title={allDefaults ? undefined : "Every Question needs a default for this"}>Use suggested defaults</button>
        </>
      )}>
      <ol className="question-list">{questions.map((q) => (
        <li key={q.number}>
          <span className="question-number" aria-hidden="true">{q.number}</span>
          <div>
            <div className="question-text"><span className="visually-hidden">{q.number}. </span>{q.text}</div>
            <div className="question-meta">
              Asked by {q.asked_by} · {q.default ? <>Suggested: <strong>{q.default}</strong></> : <em>No suggested default</em>}
            </div>
          </div>
        </li>))}</ol>
    </CardFrame>
  );
}
