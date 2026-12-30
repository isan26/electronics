"""Session Flow: a conversational CrewAI Flow bound to one Project.

For this slice the Flow runs only the Lead, with read-only tools. A global
before-tool-call hook refuses any path the Project Workspace does not allow.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import threading
import uuid
from collections.abc import Callable
from typing import Any

from crewai import LLM, Agent, BaseLLM
from crewai.flow import ConversationConfig, ConversationState, Flow, listen
from crewai.hooks import register_before_llm_call_hook, register_before_tool_call_hook
from crewai.hooks.llm_hooks import LLMCallHookContext
from crewai.hooks.tool_hooks import ToolCallHookContext
from crewai.tools import BaseTool
from pydantic import BaseModel, Field, PrivateAttr

from .attachments import (AttachmentStore, assignment_block, attachment_names, input_files,
                          native_files_available, prompt_block)
from .cad import NOT_CONNECTED
from .changeset import ChangeSet
from .questions import NAME as RAISE_QUESTION, RaiseQuestion, ReplyQuestions, open_questions_block
from .inventory import COLUMNS, INVENTORY_PATH, ITEM_RULES, parse, read_inventory_text, render
from .workspace import WORKSHOP_PATH, PathRefused, ProjectWorkspace, read_workshop_profile

CONTEXT_FILES = [
    ("Project Instructions (AGENTS.md)", "AGENTS.md"),
    ("Glossary (GLOSSARY.md)", "GLOSSARY.md"),
    ("README (README.md)", "README.md"),
    ("Memory (.crew/memory.md)", ".crew/memory.md"),
]

NEW_PROJECT_CONTEXT = (
    "This Session has no Project yet. The user describes a new device. Once you understand it, "
    "call propose_new_project once to propose the scaffold (folder, title, description, README, "
    "AGENTS.md Project Instructions, GLOSSARY.md). Ask a short question first only if the "
    "description is too vague to name the Project."
)
NO_AGENTS_NOTE = (
    "Note: this Project has no AGENTS.md (Project Instructions). Include a starter AGENTS.md, "
    "based on the Project's files, in this run's Change Set using propose_change."
)

LlmFactory = Callable[[str], BaseLLM]

STOPPED_NOTE = "Stopped by the user before the reply finished."


from .crew import (  # noqa: E402
    LEAD, SPECIALISTS, STOREKEEPER, DelegateToSpecialist, FetchPage, WebSearch, cad_note, kicad_note, default_llm_factory,
    lead_backstory, model_for, qa_task, specialist_agent, storekeeper_agent,
)


# -- tools ------------------------------------------------------------------

class _PathArgs(BaseModel):
    path: str = Field(".", description="Path relative to the Project root")


class _SearchArgs(BaseModel):
    query: str = Field(..., description="Text to search for (case-insensitive)")
    path: str = Field(".", description="Folder or file to search, relative to the Project root")


class _WorkspaceTool(BaseTool):
    _ws: ProjectWorkspace = PrivateAttr()

    def __init__(self, ws: ProjectWorkspace, **kw: Any):
        super().__init__(**kw)
        self._ws = ws

    def _guard(self, fn: Callable[[], Any]) -> str:
        try:
            out = fn()
        except PathRefused as e:
            return f"Refused: {e}"
        return "\n".join(out) if isinstance(out, list) else str(out)


class ListFiles(_WorkspaceTool):
    name: str = "list_files"
    description: str = "List the files and folders in a folder of the Project."
    args_schema: type[BaseModel] = _PathArgs

    def _run(self, path: str = ".") -> str:
        return self._guard(lambda: self._ws.list(path) or "(empty)")


class ReadFile(_WorkspaceTool):
    name: str = "read_file"
    description: str = "Read a text file of the Project."
    args_schema: type[BaseModel] = _PathArgs

    def _run(self, path: str = ".") -> str:
        return self._guard(lambda: self._ws.read(path))


class SearchFiles(_WorkspaceTool):
    name: str = "search_files"
    description: str = "Search the Project's text files for a string; returns path:line: text."
    args_schema: type[BaseModel] = _SearchArgs

    def _run(self, query: str, path: str = ".") -> str:
        return self._guard(lambda: self._ws.search(query, path) or "(no matches)")


def read_tools(ws: ProjectWorkspace) -> list[BaseTool]:
    return [ListFiles(ws), ReadFile(ws), SearchFiles(ws)]


class _ProposeArgs(BaseModel):
    path: str = Field(..., description="File path relative to the Project root")
    content: str = Field("", description="The complete new content of the file (ignored when delete is true)")
    delete: bool = Field(False, description="True to propose deleting the file")


class ProposeChange(_WorkspaceTool):
    name: str = "propose_change"
    description: str = (
        "Propose creating, changing or deleting one Project file. It is added to the Change Set; "
        "nothing in the Project changes until the user approves the whole Change Set."
    )
    args_schema: type[BaseModel] = _ProposeArgs

    def _run(self, path: str, content: str = "", delete: bool = False) -> str:
        return self._guard(lambda: ChangeSet(self._ws).propose(path, content, delete))


class _CopyArgs(BaseModel):
    attachment: str = Field(..., description="The name of one of the user's Attachments in this Session")
    path: str = Field(..., description="Where to put the copy, relative to the Project root, "
                                       "e.g. docs/datasheets/A3144.pdf")


class CopyAttachment(_WorkspaceTool):
    name: str = "copy_attachment"
    description: str = (
        "Propose keeping one of the user's Attachments in the Project by copying it, byte for byte, to a "
        "path. It is added to the Change Set like any other file; nothing in the Project changes until "
        "the user approves the whole Change Set."
    )
    args_schema: type[BaseModel] = _CopyArgs
    _store: AttachmentStore = PrivateAttr()

    def __init__(self, ws: ProjectWorkspace, store: AttachmentStore, **kw: Any):
        super().__init__(ws, **kw)
        self._store = store

    def _run(self, attachment: str, path: str) -> str:
        store = self._store
        rec = store.find(attachment)
        if rec is None:
            return f"Refused: {store.unknown_note([attachment])}"
        return self._guard(lambda: ChangeSet(self._ws).propose_copy(path, store.path(rec), rec["name"], rec["kind"]))


# -- path guard and stop hooks -------------------------------------------------

_agent_workspaces: dict[str, ProjectWorkspace] = {}
_agent_cancels: dict[str, threading.Event] = {}  # agent id -> its Session's Stop flag
_agent_questions: dict[str, RaiseQuestion] = {}  # Specialist agent id -> its raise_question tool
_hook_lock = threading.Lock()
_hook_installed = False


def _stopped(agent: Any) -> bool:
    cancel = _agent_cancels.get(str(getattr(agent, "id", "")))
    return cancel is not None and cancel.is_set()


def _path_guard(ctx: ToolCallHookContext) -> bool | None:
    agent_id = str(getattr(ctx.agent, "id", ""))
    ws = _agent_workspaces.get(agent_id)
    if ws is None:
        return None  # not one of ours
    if _stopped(ctx.agent):
        return False  # the user pressed Stop: no new tool call starts
    asked = _agent_questions.get(agent_id)
    if asked is not None and asked.raised and ctx.tool_name != RAISE_QUESTION:
        return False  # a Specialist that raised a Question ends its Assignment
    path = (ctx.tool_input or {}).get("path", ".")
    if not isinstance(path, str) or not ws.allowed(path):
        return False
    return None


def _stop_guard(ctx: LLMCallHookContext) -> bool | None:
    """After Stop, no new model call starts (blocking raises out of the agent's kickoff)."""
    return False if _stopped(ctx.agent) else None


def install_path_guard() -> None:
    global _hook_installed
    with _hook_lock:
        if not _hook_installed:
            register_before_tool_call_hook(_path_guard)
            register_before_llm_call_hook(_stop_guard)
            _hook_installed = True


# -- the flow -----------------------------------------------------------------

def workshop_context(ws: ProjectWorkspace) -> str:
    """The Workshop Profile and its Inventory, read fresh each run, for every agent: the Lead, every
    Specialist and the Storekeeper (inside storekeeper_context)."""
    if ws.app_dir is None:
        return ""
    text = read_workshop_profile(ws.app_dir).strip()
    raw = read_inventory_text(ws.app_dir)
    try:
        items = render(parse(raw)) or "(empty)"
    except ValueError:
        items = raw.strip()  # hand-edited into an unreadable shape: show it as it is
    return (f"## Workshop Profile ({WORKSHOP_PATH})\n\nFacts about the user's workshop that hold in every "
            "Project. Do not ask for what is here. To change it, propose_change with the path "
            f"{WORKSHOP_PATH} and the complete new content.\n\n{text or '(empty)'}\n\n"
            f"## Inventory ({INVENTORY_PATH})\n\nEverything the user owns (components, boards, modules, "
            "tools, printers, filament and other materials), one Item per line: name (value) — notes. "
            "To change it, propose_change with the path "
            f"{INVENTORY_PATH} and the complete new CSV, header {','.join(COLUMNS)}.\n\n{items}")


def storekeeper_context(ws: ProjectWorkspace) -> str:
    """The Storekeeper's context: the Workshop Profile, the rendered Inventory, and the raw CSV
    it edits (a proposed Inventory is the complete new file)."""
    raw = read_inventory_text(ws.app_dir).strip() or ",".join(COLUMNS)
    return (workshop_context(ws) + f"\n\n## Current Inventory CSV ({INVENTORY_PATH})\n\nThe complete file as it "
            "is now. Edit it into the complete new CSV when you propose a change:\n\n```csv\n" + raw + "\n```")


def web_tools() -> list[BaseTool]:
    """Web lookup, for Research and the Storekeeper; the search runs on Research's model."""
    return [WebSearch(model=model_for(SPECIALISTS["research"].role)), FetchPage()]


def storekeeper_tools(ws: ProjectWorkspace, questions: ReplyQuestions) -> list[BaseTool]:
    """No Project tools, no Specialists, no CAD: web lookup, the two Workshop Profile files, Questions."""
    return [*web_tools(), ProposeChange(ws, description=(
                f"Propose the complete new content of {INVENTORY_PATH} or {WORKSHOP_PATH}, the only "
                "files you can change. It is added to the Change Set; nothing changes until the user "
                "approves the whole Change Set.")),
            RaiseQuestion(questions, STOREKEEPER.role)]


def load_context(ws: ProjectWorkspace) -> str:
    parts = []
    for title, rel in CONTEXT_FILES:
        text = ws.read_optional(rel)
        if text is not None:
            parts.append(f"## {title}\n\n{text.strip()}")
    return "\n\n".join(parts) or "(This Project has no context files yet.)"


def history_line(m: dict) -> str:
    """One earlier message for the Lead's prompt; a reply's Questions are listed after it."""
    line = f"{m['role']}: {m['content']}"
    if m.get("attachments"):
        line += f" [Attachments: {attachment_names(m['attachments'])}]"
    for q in m.get("questions") or []:
        line += (f"\n  [Question {q['number']} (asked by {q['asked_by']}): {q['text']}"
                 + (f" Suggested default: {q['default']}" if q.get("default") else "") + "]")
    return line


def make_session_flow(
    ws: ProjectWorkspace, project_title: str, llm_factory: LlmFactory, notes: list[str] | None = None,
    transcript: list[dict] | None = None, *, attachments: AttachmentStore, new_project: bool = False, cad: Any = None,
    kicad: Any = None, verifier: Any = None, cancel: threading.Event | None = None,
    questions: ReplyQuestions | None = None, open_questions: list[dict] | None = None, workshop: bool = False,
) -> Flow:
    """`notes` is drained into the next turn's prompt (e.g. a Change Set rejection reason).
    `transcript` holds the earlier messages ({role, content}); it is persisted by the app,
    so a Flow rebuilt after a restart continues the conversation.
    `cancel` is the Session's Stop flag: once set, no new tool, model or Specialist call starts.
    `questions` collects the Questions raised during the current reply (cleared as each starts).
    `open_questions` is the Session's persisted list of unanswered Questions (kept by the app):
    the Lead's next turn gets them marked UNANSWERED, with the re-ask rule.
    `attachments` is the Session's AttachmentStore, whose `current` the app sets before each turn:
    the Lead's prompt lists every Attachment of the Session and includes the text ones (see
    attachments.prompt_block)."""
    cancel = cancel if cancel is not None else threading.Event()
    questions = questions if questions is not None else ReplyQuestions()
    notes = notes if notes is not None else []
    transcript = transcript if transcript is not None else []
    open_questions = open_questions if open_questions is not None else []
    install_path_guard()

    @ConversationConfig(system_prompt="", trace_scope="turn")
    class SessionFlow(Flow[ConversationState]):
        def route_turn(self, context):
            return "ANSWER"

        @listen("ANSWER")
        def answer_user(self) -> str:
            """Every message goes to the agent answering the user: the Lead, or the Storekeeper in a
            Workshop Session (which has no Project: no Specialists, no AGENTS.md note, no QA)."""
            if workshop:
                context = storekeeper_context(ws)
            else:
                context = NEW_PROJECT_CONTEXT if new_project else load_context(ws)  # loaded at the start of every run
                if profile := workshop_context(ws):
                    context += "\n\n" + profile
            questions.clear()
            waiting_on = [dict(q) for q in open_questions]  # unanswered when this turn started
            user_message = self.state.current_user_message or ""
            registered: list[str] = []

            def register(agent: Agent) -> Agent:
                _agent_workspaces[str(agent.id)] = ws  # the path guard covers this agent
                _agent_cancels[str(agent.id)] = cancel  # and so does Stop
                ask = next((t for t in agent.tools or [] if isinstance(t, RaiseQuestion)), None)
                if ask is not None and agent.role != "Lead":
                    _agent_questions[str(agent.id)] = ask  # its Question ends its Assignment (or the Storekeeper's work)
                registered.append(str(agent.id))
                return agent

            def tools_for(key: str) -> list[BaseTool]:
                tools: list[BaseTool] = [*read_tools(ws), ProposeChange(ws),
                                         CopyAttachment(ws, attachments)]
                if key == "research":
                    tools += web_tools()
                if key != "qa":  # QA reviews the Change Set; it has no one to ask
                    tools.append(RaiseQuestion(questions, SPECIALISTS[key].role))
                return tools

            def waiting(key: str, answer: str) -> str:
                """Tell the Lead when the Specialist ended its Assignment on a Question."""
                role = SPECIALISTS[key].role
                asked = [q["number"] for q in questions.items() if q["asked_by"] == role]
                if not asked:
                    return answer
                return (f"{answer}\n\n[{role} is waiting on Question(s) "
                        f"{', '.join(map(str, asked))} for the user. They have been passed to the user: do not "
                        "guess the answer or delegate work that depends on it; end your reply.]")

            def run_specialist(key: str, task: str, wanted: list[str] = ()) -> str:
                if cancel.is_set():
                    return STOPPED_NOTE
                # Only the Attachments the Lead names for this Assignment reach the Specialist.
                picked, unknown = attachments.pick(wanted)
                native = native_files_available()
                files = input_files(attachments, picked, native)
                if block := assignment_block(attachments, picked, native=native):
                    task = f"{task}\n\n{block}"
                kickoff = {"input_files": files} if files else {}

                def answer(raw: str) -> str:
                    raw = waiting(key, raw)
                    if unknown:
                        raw += f"\n\n[Not passed to {SPECIALISTS[key].role}: {attachments.unknown_note(unknown)}.]"
                    return raw
                if waiting_on and key != "qa":  # the answer reaches the work
                    task += ("\n\nOpen Questions from the previous reply:\n"
                             + "\n".join(f"{q['number']}. {q['text']}" for q in waiting_on)
                             + f"\nThe user's reply to them: {user_message}")
                llm = llm_factory(SPECIALISTS[key].role)
                adapter, tool_name, note = {"mechanical": (cad, "FreeCAD", cad_note),
                                            "pcb": (kicad, "KiCad", kicad_note)}.get(key, (None, None, None))
                if tool_name:
                    status = (adapter.status() if adapter is not None else
                              {"available": False, "message": f"{tool_name} not available"})
                    if not status["available"]:
                        task = f"{status['message']} You cannot use {tool_name} in this run; say so.\n\n{task}"
                    else:
                        out_dir = ChangeSet(ws).files_dir
                        with adapter.tools(out_dir) as cad_tools:
                            task = note(out_dir) + "\n\n" + task
                            agent = register(specialist_agent(key, tools_for(key) + list(cad_tools), llm, context))
                            return answer(agent.kickoff(task, **kickoff).raw)
                agent = register(specialist_agent(key, tools_for(key), llm, context))
                return answer(agent.kickoff(task, **kickoff).raw)

            if workshop:
                answering = register(storekeeper_agent(storekeeper_tools(ws, questions),
                                                       llm_factory(STOREKEEPER.role), context))
            else:
                lead_tools = [*read_tools(ws), ProposeChange(ws), CopyAttachment(ws, attachments),
                              DelegateToSpecialist(run_specialist, cancel=cancel, questions=questions),
                              RaiseQuestion(questions, "Lead")]
                if new_project:
                    from .scaffold import ProposeNewProject
                    lead_tools.insert(0, ProposeNewProject(ws))
                answering = register(Agent(
                    role="Lead",
                    goal=("Help the user start a new electronics Project." if new_project else
                          f"Help the user with the electronics Project '{project_title}'."),
                    backstory=lead_backstory(context),
                    tools=lead_tools,
                    llm=llm_factory("Lead"),
                    max_iter=15,
                ))
            try:
                history = "\n".join(history_line(m) for m in transcript)
                prompt = self.state.current_user_message or ""
                native = native_files_available()  # else the Fallback: pypdf text, images by name
                files = input_files(attachments, attachments.current, native)
                if block := prompt_block(attachments, native=native):
                    prompt = f"{prompt}\n\n{block}"
                if not new_project and not workshop and ws.read_optional("AGENTS.md") is None:
                    prompt = (NO_AGENTS_NOTE + "\n\n" + prompt)
                if notes:
                    prompt = "\n".join(notes) + "\n\n" + prompt
                    notes.clear()
                if waiting_on:
                    prompt = f"{open_questions_block(waiting_on)}\n\nUser's new message:\n{prompt}"
                    if history:
                        prompt = f"Conversation so far:\n{history}\n\n{prompt}"
                elif history:
                    prompt = f"Conversation so far:\n{history}\n\nUser's new message:\n{prompt}"
                if cancel.is_set():
                    return STOPPED_NOTE
                reply = answering.kickoff(prompt, input_files=files or None).raw
                changes = ChangeSet(ws).summary()
                if changes and not workshop and not cancel.is_set():  # QA always runs last on a run that produced changes
                    gate = None
                    if verifier is not None and not new_project:  # deterministic checks first
                        from .verify import describe, run_verification
                        cs = ChangeSet(ws)
                        gate = describe(run_verification(verifier, ws.root, cs.dir, cs.entries()))
                    report = run_specialist("qa", qa_task(changes, gate))
                    save_qa_report(ChangeSet(ws).dir, report)  # full report: panel + Change Set card
                    reply = f"{reply}\n\n{qa_verdict(report)}"
                return reply
            finally:
                for aid in registered:
                    _agent_workspaces.pop(aid, None)
                    _agent_cancels.pop(aid, None)
                    _agent_questions.pop(aid, None)

    return SessionFlow()


# -- QA report ----------------------------------------------------------------

QA_REPORT = "qa_report.md"  # in staging, beside the staged files: never applied
_VERDICT_RE = re.compile(r"\bQA\s*[:\-]\s*\**\s*(pass|fail)", re.I)


def qa_verdict(report: str) -> str:
    """The one-line verdict kept in the Lead's reply (the full report lives elsewhere)."""
    m = _VERDICT_RE.search(report or "")
    word = m.group(1).lower() if m else "see report"
    return f"QA: {word} (full report under QA in the Crew panel)"


def save_qa_report(staging: Path, report: str) -> None:
    staging.mkdir(parents=True, exist_ok=True)
    (staging / QA_REPORT).write_text(report or "")


def load_qa_report(staging: Path) -> str | None:
    try:
        return (staging / QA_REPORT).read_text()
    except OSError:
        return None


# -- memory summariser -------------------------------------------------------

MEMORY_PROMPT = """You keep three short files of lasting facts (not transcripts):
- Memory (markdown): decisions, facts and preferences about THIS electronics Project.
- Workshop Profile (markdown): the user's standing preferences and other facts about their workshop
  that hold for every Project but are not things they own (units, assembly style, habits).
- Inventory (CSV, header name,value,notes): everything the user owns: components, boards, modules,
  tools, 3D printers (with their bed sizes and nozzles in notes), filament and other materials.
Given the three files and the latest exchange, decide whether any should change.
Route each fact by kind:
a thing the user owns (or no longer owns) goes to the Inventory and NOT to either markdown file;
any other workshop fact goes to the Workshop Profile and NOT to Memory; a fact about this Project
goes to Memory. This holds for answers to the Crew's Questions (e.g. the printer's bed size belongs in
that printer's Inventory notes) and for facts the user mentions in passing (e.g. "I just got a P1S",
"I just bought ten BC547s", "I only want through-hole from now on").
Keep one line per fact: when a new fact contradicts or updates a line, replace that line instead of
adding a second one; keep the Workshop Profile's headings and every unrelated line as they are.
""" + ITEM_RULES + """
Reply exactly NO_CHANGE if no file should change. Otherwise reply with only the file(s) that
change, each complete, in this format:
<memory>
complete new Memory file
</memory>
<workshop>
complete new Workshop Profile file
</workshop>
<inventory>
complete new Inventory CSV, header row first
</inventory>"""

MEMORY = ".crew/memory.md"
_BLOCK_RE = {tag: re.compile(rf"<{tag}>(.*?)</{tag}>", re.S) for tag in ("memory", "workshop", "inventory")}


def _current(ws: ProjectWorkspace, cs: ChangeSet, path: str, on_disk: str | None) -> str:
    """The file as this reply leaves it: its staged content if the Crew already staged it."""
    if cs.entries().get(path) in ("add", "change"):
        try:
            return (cs.files_dir / path).read_text(encoding="utf-8")
        except OSError:
            pass
    return on_disk or ""


def parse_memory_reply(out: str) -> dict[str, str]:
    """{'memory'|'workshop'|'inventory': new content} for each well-formed block; anything else is no change."""
    found = {}
    for tag, rx in _BLOCK_RE.items():
        blocks = rx.findall(out)
        if len(blocks) == 1 and blocks[0].strip():  # missing, repeated or empty -> leave the file alone
            found[tag] = blocks[0].strip() + "\n"
    return found


def propose_memory(ws: ProjectWorkspace, llm_factory: LlmFactory, user: str, reply: str,
                   answered: list[dict] | None = None) -> bool:
    """The Memory-update pass: one summariser call proposes updates to Memory and to the
    Workshop Profile, staged in the Change Set. True if anything was staged.
    `answered` are the Questions the user's message closed (see questions.close_questions)."""
    cs = ChangeSet(ws)
    current = _current(ws, cs, MEMORY, ws.read_optional(MEMORY))
    profile = _current(ws, cs, WORKSHOP_PATH, read_workshop_profile(ws.app_dir)) if ws.app_dir else None
    asked = ""
    if answered:
        asked = ("Questions the Crew asked, which the user's message answers:\n" + "\n".join(
            f"{q['number']}. {q['text']} (asked by {q['asked_by']}"
            + (f"; suggested default: {q['default']}" if q.get("default") else "") + ")" for q in answered)
            + f"\nThe user's answer: {answered[0]['answer']}\n\n")
    inventory = _current(ws, cs, INVENTORY_PATH, read_inventory_text(ws.app_dir)) if ws.app_dir else None
    shown_profile = ("" if profile is None else
                     f"Current Workshop Profile:\n{profile.strip() or '(empty)'}\n\n"
                     f"Current Inventory (CSV):\n{inventory.strip() or ','.join(COLUMNS)}\n\n")
    out = llm_factory("Memory").call([
        {"role": "system", "content": MEMORY_PROMPT},
        {"role": "user", "content": f"Current Memory:\n{current or '(empty)'}\n\n{shown_profile}"
                                    f"{asked}User: {user}\n\nCrew: {reply}"},
    ])
    new = parse_memory_reply(out if isinstance(out, str) else str(out))
    staged = False
    if "memory" in new and new["memory"].strip() != current.strip():
        cs.propose(MEMORY, new["memory"])
        staged = True
    if profile is not None and "workshop" in new and new["workshop"].strip() != profile.strip():
        cs.propose(WORKSHOP_PATH, new["workshop"])
        staged = True
    if inventory is not None and "inventory" in new and new["inventory"].strip() != inventory.strip():
        try:
            cs.propose(INVENTORY_PATH, new["inventory"])  # validates the CSV
            staged = True
        except PathRefused:
            pass  # an invalid Inventory is no change
    return staged


class Session:
    def __init__(self, record: Any, flow: Flow, ws: ProjectWorkspace, attachments: AttachmentStore,
                 cancel: threading.Event | None = None, questions: ReplyQuestions | None = None):
        self.record = record  # SessionRecord: persisted messages, notes, approval
        self.id = record.id
        self.project_id = record.project_id
        self.flow = flow
        self.ws = ws
        self.notes: list[str] = record.notes
        self.lock = threading.Lock()  # held by the running reply until its Flow has ended
        self.cancel = cancel if cancel is not None else threading.Event()  # Stop; shared with the Flow
        self.questions = questions if questions is not None else ReplyQuestions()  # shared with the Flow
        self.running = False  # a reply is streaming (Stop applies)
        self.draining = False  # a stopped reply's last in-flight call is still finishing
        self.replying: dict | None = None  # the user message whose reply is running, until it is saved
        self.progress: Callable[[], dict] | None = None  # the running reply's text so far and Assignments
        self.attachments = attachments  # the Session's Attachments; shared with the Flow

        self.ended = False  # a draft the user left while a reply was running: dropped on release

    @property
    def is_draft(self) -> bool:
        """A new-Project Session whose scaffold isn't applied yet (its workspace is temporary)."""
        from .scaffold import ScaffoldWorkspace
        return isinstance(self.ws, ScaffoldWorkspace)

    @property
    def is_workshop(self) -> bool:
        """A Workshop Session: the user and the Storekeeper, with no Project."""
        from .workshop import WorkshopWorkspace
        return isinstance(self.ws, WorkshopWorkspace)

    # What differs by kind of Session, for the app (the flow has its own: see make_session_flow).
    @property
    def answering(self) -> str:
        """The role of the agent answering the user."""
        return STOREKEEPER.role if self.is_workshop else LEAD.role

    @property
    def change_set_target(self) -> str:
        """What an approved Change Set changes."""
        return "Workshop Profile" if self.is_workshop else "Project"

    def end_draft(self) -> None:
        """The draft ends (left by the user, or the app stops): stop its reply and drop its staged
        scaffold and Attachments, now or, if a reply holds the Session, once it releases it."""
        self.cancel.set()
        self.ended = True
        if self.lock.acquire(blocking=False):
            self.release()

    def release(self) -> None:
        """Release the Session after a reply or a decision; drops a draft that ended meanwhile."""
        if self.ended:
            self.ws.discard()
        self.lock.release()

    @property
    def interrupt_id(self) -> str | None:
        return self.record.interrupt_id

    @interrupt_id.setter
    def interrupt_id(self, value: str | None) -> None:
        self.record.interrupt_id = value
