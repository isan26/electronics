"""Assignment lifecycle events for the Crew panel.

An Assignment is one piece of work the Lead hands to one Specialist during a
reply (QA's review counts as one too). This wraps the AG-UI translator and adds
CUSTOM events built from the same CrewAI stream frames:

* ``assignment_started``  {id, role, task, attachments}; attachments = names of the Session's
  Attachments the Assignment received (those the Lead named that exist)
* ``assignment_tool_call``  {assignment_id, role, tool_call_id, name, args}
* ``assignment_tool_result`` {assignment_id, role, tool_call_id, result}
* ``assignment_finished`` {id, role, status, answer}; status is done, error or stopped

Every Specialist runs as a standalone agent inside the Lead's
``delegate_to_specialist`` call, so its ``lite_agent_execution_*`` frames
bracket the Assignment. Tool calls are attributed by agent role: a call by a
Specialist with an open Assignment carries that Assignment's id; the Lead's own
calls carry ``assignment_id: None`` and ``role: "Lead"``. The plain TOOL_CALL_*
events are still emitted for every call.
"""
from __future__ import annotations

import json
import uuid
from collections import defaultdict, deque
from collections.abc import Callable
from typing import Any

from ag_ui.core import events as E

from .agui_bridge import AGENT_END, AGENT_START, AguiTranslator, _get
from .attachments import AttachmentStore
from .crew import SPECIALISTS

LEAD = "Lead"
DELEGATE = "delegate_to_specialist"
AGENT_ERROR = {"agent_execution_error", "lite_agent_execution_error"}


def _args(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    try:
        out = json.loads(value or "{}")
    except (TypeError, ValueError):
        return {"raw": str(value)}
    return out if isinstance(out, dict) else {"raw": out}


class AssignmentTracker:
    """Translate one reply's frames, adding Assignment events."""

    def __init__(self, tr: AguiTranslator, stopped: Callable[[], bool] = lambda: False,
                 attachments: AttachmentStore | None = None, answering: str = LEAD) -> None:
        self.tr = tr
        self.answering = answering  # the agent answering the user: the Lead, or the Storekeeper in a Workshop Session
        self.stopped = stopped  # after Stop, Assignments that end finish as "stopped"
        self.attachments = attachments  # the Session's, to name those each Assignment receives
        self.open: dict[str, str] = {}  # Specialist role -> open Assignment id
        self._tasks: dict[str, deque[tuple[str, list[str]]]] = defaultdict(deque)  # role -> (task, Attachment names) handed over
        self._roles: dict[str, str] = {}  # tool_call_id -> role
        self.lead_calls: list[dict] = []
        self.assignments: list[dict] = []

    def saved(self) -> dict:
        """This reply's Assignments as kept in the Session record (same shape as the panel's state)."""
        return {"lead_calls": self.lead_calls, "assignments": self.assignments}

    def _note(self, events: list[E.BaseEvent]) -> list[E.BaseEvent]:
        """Fold the Assignment events into the saved record (mirrors the panel's crewReducer)."""
        for ev in events:
            if not isinstance(ev, E.CustomEvent):
                continue
            v = ev.value
            if ev.name == "assignment_started":
                self.assignments.append({"id": v["id"], "role": v["role"], "task": v["task"],
                                         "attachments": v["attachments"], "status": "working", "answer": "",
                                         "calls": []})
            elif ev.name == "assignment_finished":
                for a in self.assignments:
                    if a["id"] == v["id"]:
                        a.update(status=v["status"], answer=v["answer"])
            elif ev.name in ("assignment_tool_call", "assignment_tool_result"):
                if ev.name == "assignment_tool_call" and v["name"] == DELEGATE:
                    continue
                calls = self.lead_calls if v["assignment_id"] is None else next(
                    (a["calls"] for a in self.assignments if a["id"] == v["assignment_id"]), None)
                if calls is None:
                    continue
                if ev.name == "assignment_tool_call":
                    args = {k: (x[:300] + "…" if isinstance(x, str) and len(x) > 300 else x)
                            for k, x in v["args"].items()}
                    calls.append({"id": v["tool_call_id"], "name": v["name"], "args": args, "done": False})
                else:
                    for c in calls:
                        if c["id"] == v["tool_call_id"]:
                            c["done"] = True
        return events

    def frame(self, frame: Any) -> list[E.BaseEvent]:
        return self._note(self._frame(frame))

    def _frame(self, frame: Any) -> list[E.BaseEvent]:
        ftype = _get(frame, "type", "")
        data = _get(frame, "data") or {}
        out = self.tr.frame(frame)

        if ftype in AGENT_ERROR:
            role = data.get("agent_role") or (data.get("agent_info") or {}).get("role")
            if role in self.open:
                status = "stopped" if self.stopped() else "error"
                out.append(self._finished(role, status, str(data.get("error") or "")))
            return out

        if ftype in AGENT_START or ftype in AGENT_END:
            role = data.get("agent_role") or (data.get("agent_info") or {}).get("role")
            if not role or role == self.answering:
                return out
            if ftype in AGENT_START:
                queue = self._tasks.get(role)
                task, names = queue.popleft() if queue else (str(data.get("messages") or ""), [])
                aid = f"as-{uuid.uuid4().hex[:10]}"
                self.open[role] = aid
                out.append(E.CustomEvent(name="assignment_started",
                                         value={"id": aid, "role": role, "task": task, "attachments": names}))
            elif role in self.open:
                out.append(self._finished(role, "stopped" if self.stopped() else "done",
                                          str(data.get("output") or "")))
            return out

        if ftype == "tool_usage_started":
            role = data.get("agent_role") or self.answering
            args = _args(data.get("tool_args"))
            if role == self.answering and data.get("tool_name") == DELEGATE:
                spec = SPECIALISTS.get(str(args.get("specialist", "")).strip().lower())
                if spec is not None:
                    wanted = args.get("attachments")
                    wanted = [str(a) for a in wanted] if isinstance(wanted, list) else []
                    received = ([a["name"] for a in self.attachments.pick(wanted)[0]]
                                if wanted and self.attachments is not None else [])
                    self._tasks[spec.role].append((str(args.get("task", "")), received))
            for ev in out:
                if isinstance(ev, E.ToolCallStartEvent):
                    self._roles[ev.tool_call_id] = role
                    out = out + [E.CustomEvent(name="assignment_tool_call", value={
                        "assignment_id": self.open.get(role), "role": role, "tool_call_id": ev.tool_call_id,
                        "name": ev.tool_call_name, "args": args})]
            return out

        if ftype == "tool_usage_finished":
            for ev in out:
                if isinstance(ev, E.ToolCallResultEvent):
                    role = self._roles.pop(ev.tool_call_id, data.get("agent_role") or self.answering)
                    out = out + [E.CustomEvent(name="assignment_tool_result", value={
                        "assignment_id": self.open.get(role), "role": role, "tool_call_id": ev.tool_call_id,
                        "result": ev.content})]
            return out

        return out

    def close(self, status: str) -> list[E.BaseEvent]:
        """Finish every Assignment still open (e.g. the reply failed)."""
        return self._note([self._finished(role, status, "") for role in list(self.open)])

    def _finished(self, role: str, status: str, answer: str) -> E.CustomEvent:
        aid = self.open.pop(role)
        return E.CustomEvent(name="assignment_finished",
                             value={"id": aid, "role": role, "status": status, "answer": answer})
