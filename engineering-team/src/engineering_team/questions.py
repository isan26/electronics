"""Questions: what the Lead or a Specialist needs from the user before the work can go on.

Every agent but QA gets its own `raise_question` tool, bound to its role. Calling it records
the Question on the current reply (`ReplyQuestions`, shared by the Session's Flow and the app).
At the end of the reply the app emits a CUSTOM `questions` event and saves the Questions on
the reply message.

After a Specialist raises a Question, the path guard (session.py) refuses its other tool
calls, so its Assignment ends with an answer to the Lead saying it is waiting. After any
Question in a reply, `delegate_to_specialist` starts no further Specialist.
"""
from __future__ import annotations

import threading
from typing import Any

from crewai.tools import BaseTool
from pydantic import BaseModel, Field, PrivateAttr

NAME = "raise_question"

ASK_RULE = (
    "Ask versus assume: when a fact that decides whether the work fits, works or is safe is "
    "missing (e.g. the printer's bed size against the part's size, the supply voltage, the target "
    "board) and it is not in the Workshop Profile, the Project files, Memory or the conversation, do not guess: call "
    "raise_question, with a suggested default when there is a sensible one. Fill smaller gaps "
    "yourself with a stated Assumption, and list your Assumptions in your answer."
)


class ReplyQuestions:
    """The Questions raised during one reply, numbered from 1 in the order asked."""

    def __init__(self) -> None:
        self._items: list[dict] = []
        self._lock = threading.Lock()

    def add(self, text: str, default: str | None, asked_by: str) -> int:
        with self._lock:
            n = len(self._items) + 1
            self._items.append({"number": n, "text": text.strip(), "asked_by": asked_by,
                                "default": (default or "").strip() or None})
            return n

    def items(self) -> list[dict]:
        with self._lock:
            return [dict(q) for q in self._items]

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

    def __bool__(self) -> bool:
        return bool(self._items)


class _QuestionArgs(BaseModel):
    question: str = Field(..., description="The Question for the user, short and self-contained")
    default: str | None = Field(None, description="A suggested default answer, if there is a sensible one")


class RaiseQuestion(BaseTool):
    name: str = NAME
    description: str = (
        "Ask the user a Question, when a fact that decides whether the work fits, works or is safe is "
        "missing and cannot be found in the Project, Memory or the conversation. It is shown to the user "
        "in a Question card, and the reply ends there. Do not use it for small gaps: state an Assumption."
    )
    args_schema: type[BaseModel] = _QuestionArgs
    _log: ReplyQuestions = PrivateAttr()
    _role: str = PrivateAttr()
    _raised: bool = PrivateAttr(default=False)

    def __init__(self, log: ReplyQuestions, role: str, **kw: Any):
        super().__init__(**kw)
        self._log = log
        self._role = role

    @property
    def raised(self) -> bool:
        return self._raised

    def _run(self, question: str, default: str | None = None) -> str:
        if not str(question or "").strip():
            return "Give the Question's text."
        n = self._log.add(str(question), default, self._role)
        self._raised = True
        if self._role == "Lead":
            return (f"Recorded as Question {n}. The user sees it in a Question card, so do not repeat it in "
                    "your reply. Raise any other Question now. Then delegate nothing more and do no work that "
                    "depends on the answer: finish your reply, saying briefly that you are waiting for the "
                    "answer, and list any Assumptions.")
        if self._role == "Storekeeper":
            return (f"Recorded as Question {n}. The user sees it in a Question card, so do not repeat it in your "
                    "reply. Raise any other Question now. Then stop: your other tools are now refused, so nothing "
                    "is proposed until the user answers. Finish your reply at once, saying briefly what you are "
                    "waiting for.")
        return (f"Recorded as Question {n}; the Lead passes it to the user. Raise any other Question now. "
                "Then stop: your other tools are now refused. Give your final answer to the Lead at once: say "
                "you are waiting on the Question(s), what you did so far, and the Assumptions you made.")


# -- open Questions across replies (ticket 17) ------------------------------------------

REASK_RULE = (
    "Open Questions: when the user's new message does not answer the open (UNANSWERED) Questions, for "
    "example it asks something else such as where the files are, do not take it as permission to go ahead. "
    "Answer what it asks if you can, then raise each still-unanswered Question again with raise_question "
    "(before you delegate anything), and do no work that depends on it. When the user answers, use the "
    "answers: put them in the task of the Specialist that needs them. When the user tells you to use your "
    "defaults (e.g. 'use your defaults', or the message 'Use the suggested defaults for the open Questions'), "
    "go on with the suggested defaults and list them as Assumptions."
)


def _key(text: str) -> str:
    return " ".join(str(text).lower().split())


def open_questions_block(open_qs: list[dict]) -> str:
    """The open Questions, as the Lead sees them at the start of its next turn."""
    lines = [f"{q['number']}. {q['text']} (asked by {q['asked_by']}; "
             + (f"suggested default: {q['default']}" if q.get("default") else "no suggested default") + ")"
             for q in open_qs]
    return ("UNANSWERED open Questions from your previous reply. The user has not answered them yet; "
            "their new message below may or may not answer them:\n" + "\n".join(lines) + "\n"
            "Rule: if the new message does not answer a Question, raise it again with raise_question "
            "instead of proceeding, and do not stage or delegate work that depends on it. If it answers it, "
            "or tells you to use your defaults, go on (with the answer or the suggested default). Any open "
            "Question you do not raise again in this reply counts as answered.")


def close_questions(open_qs: list[dict], raised: list[dict], user_text: str) -> tuple[list[dict], list[dict]]:
    """After a reply has finished: (still open, just closed).

    The Lead decides, by raising again or not: an open Question that this reply raised again (same
    text, ignoring case and spacing) stays open, under its new number; one it did not raise again is
    closed, with the user's message as the answer. Questions new in this reply are open."""
    again = {_key(q["text"]) for q in raised}
    closed = [q | {"answer": user_text} for q in open_qs if _key(q["text"]) not in again]
    return [dict(q) for q in raised], closed
