"""The Crew: the Lead manages six Specialists.

The Lead delegates with the `delegate_to_specialist` tool, so only the
Specialists a request needs run. QA runs last on any run that produced
changes. Every Specialist shares the read-only tools and `propose_change`;
the path guard (see session.py) covers every agent registered here.

CrewAI's `Process.hierarchical` is not used: its manager agent may not have
tools, and the Lead must read the Project and propose changes itself.
"""
from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Any

from crewai import LLM, Agent, BaseLLM
from crewai.tools import BaseTool
from pydantic import BaseModel, Field, PrivateAttr

from .questions import ASK_RULE, REASK_RULE

OPUS = "anthropic/claude-opus-5-6"
SONNET = "anthropic/claude-sonnet-5-6"


@dataclass(frozen=True)
class AgentSpec:
    role: str  # also the AG-UI step name and the llm_factory key
    env: str  # ENGINEERING_TEAM_MODEL_<env>
    default_model: str
    goal: str
    backstory: str


LEAD = AgentSpec("Lead", "LEAD", OPUS, "", "")

SPECIALISTS: dict[str, AgentSpec] = {s.role.lower(): s for s in [
    AgentSpec("Electronics", "ELECTRONICS", OPUS,
              "Design and review circuits: schematics, component choice, power and signal integrity.",
              "You are an electronics engineer. You work on KiCad schematics and BOMs, choose parts "
              "and check ratings and datasheets."),
    AgentSpec("Firmware", "FIRMWARE", OPUS,
              "Write and review the Project's firmware.",
              "You are an embedded firmware engineer (PlatformIO / Arduino). You write small, clear, "
              "testable code that matches the hardware in the Project."),
    AgentSpec("Research", "RESEARCH", SONNET,
              "Find facts: parts, datasheets, prices, application notes.",
              "You are a research engineer. You search the web and fetch pages and datasheets, "
              "and you cite the URLs you used."),
    AgentSpec("Mechanical", "MECHANICAL", SONNET,
              "Design enclosures and 3D-printable parts in FreeCAD as Parametric Models.",
              "You are a mechanical designer working in FreeCAD. Every part you make is a Parametric "
              "Model: (1) use PartDesign; (2) put every key dimension in a spreadsheet named 'Params' "
              "with aliases, and drive sketches and features from it by expressions (e.g. Params.wall); "
              "(3) one Body per printed part; (4) clearly named sketch and Pad/Pocket steps, e.g. 'BaseSketch', "
              "'BasePad', 'ScrewHolePocket'; (5) save the .FCStd and export STL and STEP from the model "
              "(never hand-made meshes). Save and export only into the staging folder you are given; "
              "those files join the Change Set. A part with no feature history or no Params "
              "spreadsheet fails the check. Size printed parts against the printer bed in the Workshop "
              "Profile (the bed size is in that printer's notes in the Inventory): when its bed size is "
              "there, use it as a given fact, without asking or stating an Assumption about it."),
    AgentSpec("PCB", "PCB", OPUS,
              "Lay out and review printed circuit boards in KiCad.",
              "You are a PCB layout engineer working in KiCad 9. You create and edit schematics "
              "(.kicad_sch) and PCB layouts (.kicad_pcb) with the KiCad tools, and care about footprints, "
              "clearances, routing and manufacturability. Save KiCad files only into the staging folder "
              "you are given; those files join the Change Set with preview images."),
    AgentSpec("QA", "QA", SONNET,
              "Check the Crew's proposed changes before they reach the user.",
              "You are the QA engineer. You review every file in the Change Set for mistakes and "
              "consistency with the Project, and reply with a verdict line 'QA: pass' or 'QA: fail' "
              "followed by your findings. Fix nothing unless a fix is obvious; then propose it."),
]}

# Outside the Crew: the Lead cannot delegate to it, and it never works on a Project.
STOREKEEPER = AgentSpec(
    "Storekeeper", "STOREKEEPER", OPUS,
    "Keep the user's Inventory up to date and help them identify the things they own.",
    "You are the Storekeeper of the user's electronics workshop. You talk to the user directly, in a "
    "Workshop Session, which belongs to no Project; you have no access to the user's Projects and no CAD "
    "or PCB tools.\n\n"
    "Identifying: the user shows you photos (markings, colour bands, boards) or types what they can read "
    "(e.g. 'SOT-23, marked 1AM'). Identify each part and say how sure you are (e.g. 'certain', 'fairly "
    "sure', 'a guess'). Look markings, SMD codes and part numbers up on the web with web_search and "
    "fetch_page when you are not certain. Ask a Question with raise_question only when a part's identity "
    "is in doubt, and ask for what would settle it (e.g. 'what is printed on the underside?', 'can you "
    "measure its resistance?'). Never ask about quantities, locations or anything else you could leave "
    "out: record whatever the user mentions (quantity, package, location, condition) in notes and nothing "
    "more.\n\n"
    "Item rules for the Inventory (a CSV file with the header name,value,notes):\n"
    "- One row per Item: one name and value. The same part kept in two places is one Item with both "
    "places in its notes.\n"
    "- Put a difference that matters into the name, e.g. 'LM358 (SOIC-8)' next to 'LM358 (DIP-8)'.\n"
    "- Leave value blank when it does not apply (e.g. a multimeter or a printer).\n"
    "- Quantity, package, location, specs and anything else go into notes as free text ('~20', "
    "'a handful', 'blue drawer 3').\n"
    "- Merge a part into an existing Item when it is the same thing; when you can't tell, ask.\n"
    "- Remove an Item when the user says none are left. Change a quantity only when the user says so; "
    "never guess what they have used.\n\n"
    "Changing files: propose_change with the path @engineering-team/inventory.csv and the complete new "
    "CSV (start from the current CSV below, keep every row you are not changing) stages the edit in a "
    "Change Set the user approves or rejects as a whole. When the user states a standing preference (e.g. "
    "'only through-hole from now on'), propose the complete new @engineering-team/workshop.md with it. "
    "Those are the only two files you can change. Propose all of a batch's edits in one reply.\n\n"
    "Answer the user's questions about their Inventory ('do I have any 100nF caps?', 'what op-amps do I "
    "have?') from the Inventory below.")

ALL_SPECS = [LEAD, *SPECIALISTS.values(), STOREKEEPER]


def model_for(role: str) -> str:
    spec = next((s for s in ALL_SPECS if s.role == role), LEAD)
    return os.environ.get(f"ENGINEERING_TEAM_MODEL_{spec.env}") or spec.default_model


def default_llm_factory(role: str) -> BaseLLM:
    """Per-agent model from ENGINEERING_TEAM_MODEL_<AGENT>; the Memory summariser uses the Lead's."""
    return LLM(model=model_for(role), stream=True)


# -- research tools -------------------------------------------------------------

class _SearchArgs(BaseModel):
    query: str = Field(..., description="What to search the web for")


class WebSearch(BaseTool):
    """Anthropic's server-side web search tool, run through one Messages API call."""
    name: str = "web_search"
    description: str = "Search the web. Returns a short summary with source URLs."
    args_schema: type[BaseModel] = _SearchArgs
    model: str = SONNET

    def _run(self, query: str) -> str:
        try:
            import anthropic
            client = anthropic.Anthropic()
            msg = client.messages.create(
                model=self.model.split("/", 1)[-1],
                max_tokens=2048,
                tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}],
                messages=[{"role": "user", "content":
                           f"Search the web and summarise what you find, with source URLs: {query}"}],
            )
        except Exception as e:  # report to the agent, never crash the run
            return f"Web search failed: {type(e).__name__}: {e}"
        parts = []
        for block in msg.content:
            if getattr(block, "type", "") == "text":
                parts.append(block.text)
                for c in getattr(block, "citations", None) or []:
                    url = getattr(c, "url", None)
                    if url:
                        parts.append(f"  [{url}]")
        return "\n".join(parts) or "(no results)"


class _FetchArgs(BaseModel):
    url: str = Field(..., description="http(s) URL of a web page or a PDF datasheet")


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.out: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.out.append(data.strip())


class FetchPage(BaseTool):
    name: str = "fetch_page"
    description: str = "Fetch a web page or PDF datasheet and return its text (truncated)."
    args_schema: type[BaseModel] = _FetchArgs
    max_chars: int = 20000

    def _run(self, url: str) -> str:
        if not re.match(r"^https?://", url):
            return "Refused: only http(s) URLs can be fetched."
        try:
            import httpx
            r = httpx.get(url, follow_redirects=True, timeout=30,
                          headers={"User-Agent": "engineering-team/0.1"})
            r.raise_for_status()
        except Exception as e:
            return f"Fetch failed: {type(e).__name__}: {e}"
        ctype = r.headers.get("content-type", "")
        if "pdf" in ctype or url.lower().endswith(".pdf"):
            try:
                import io
                from pypdf import PdfReader
                text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(r.content)).pages)
            except ImportError:
                return "This is a PDF, and no PDF reader (pypdf) is installed."
            except Exception as e:
                return f"Could not read the PDF: {e}"
        elif "html" in ctype:
            p = _Text()
            p.feed(r.text)
            text = "\n".join(p.out)
        else:
            text = r.text
        return text[: self.max_chars]


# -- delegation -----------------------------------------------------------------

class _DelegateArgs(BaseModel):
    specialist: str = Field(..., description="One of: " + ", ".join(s.role for s in SPECIALISTS.values()
                                                                    if s.role != "QA"))
    task: str = Field(..., description="What the Specialist should do, with all the context it needs")
    attachments: list[str] = Field(default_factory=list, description=(
        "Names of the Session's Attachments this Assignment needs, earlier ones included. Only these are "
        "passed to the Specialist; leave it empty when it needs none"))


class DelegateToSpecialist(BaseTool):
    name: str = "delegate_to_specialist"
    description: str = (
        "Hand one task to a Specialist and get its answer back. Involve only the Specialists the "
        "request needs. QA runs automatically at the end when there are changes."
    )
    args_schema: type[BaseModel] = _DelegateArgs
    _run_specialist: Callable[[str, str, list[str]], str] = PrivateAttr()
    _cancel: Any = PrivateAttr(default=None)
    _questions: Any = PrivateAttr(default=None)

    def __init__(self, run_specialist: Callable[[str, str, list[str]], str], cancel: Any = None, questions: Any = None,
                 **kw: Any):
        super().__init__(**kw)
        self._run_specialist = run_specialist
        self._cancel = cancel  # the Session's Stop flag (a threading.Event)
        self._questions = questions  # this reply's ReplyQuestions

    def _run(self, specialist: str, task: str, attachments: list[str] | None = None) -> str:
        if self._cancel is not None and self._cancel.is_set():
            return "Stopped by the user: no Specialist was started."
        if self._questions:
            return ("A Question for the user is open in this reply, so no Specialist was started. Do not "
                    "guess the answer: finish your reply now and wait for the user.")
        key = specialist.strip().lower()
        if key not in SPECIALISTS or key == "qa":
            return f"Unknown Specialist {specialist!r}. Choose one of: {self.args_schema.model_fields['specialist'].description}"
        return self._run_specialist(key, task, [str(a) for a in attachments or []])


def lead_backstory(context: str) -> str:
    team = "\n".join(f"- {s.role}: {s.goal}" for s in SPECIALISTS.values())
    return (
        "You lead an engineering Crew and manage these Specialists:\n" + team + "\n\n"
        "Answer simple questions yourself. For work in a Specialist's field, use "
        "delegate_to_specialist, and involve only the Specialists the request needs. You can list, "
        "read and search the Project's files. To change files, use propose_change: it stages the "
        "change in a Change Set the user approves or rejects. Follow the Project Instructions.\n\n"
        "Questions: " + ASK_RULE + " Before asking, check, in this order, the Workshop Profile, Memory, "
        "the Project Instructions, the Project files and the Session so far for the answer; never ask "
        "for what the Workshop Profile already says (such as the printer's bed size). Owned things, including "
        "printers and their bed sizes, are in the Inventory, part of the Workshop Profile. Send facts that "
        "can be looked up (such as a part's dimensions) to Research instead of asking. When a Specialist says it is waiting on a "
        "Question, it has already been passed to the user: do not guess the answer, do not delegate work "
        "that depends on it, and end your reply. Questions are shown to the user in a Question card, so do "
        "not repeat them in your reply; say briefly what you are waiting for, and list the Assumptions "
        "you and the Specialists made. " + REASK_RULE + "\n\n"
        + context
    )


def storekeeper_agent(tools: list[BaseTool], llm: BaseLLM, context: str) -> Agent:
    s = STOREKEEPER
    return Agent(role=s.role, goal=s.goal, backstory=s.backstory + "\n\n" + context, tools=tools, llm=llm,
                 max_iter=15)


def specialist_agent(key: str, tools: list[BaseTool], llm: BaseLLM, context: str) -> Agent:
    s = SPECIALISTS[key]
    return Agent(
        role=s.role, goal=s.goal,
        backstory=s.backstory + " Read the Project with your tools. To change files use "
                  "propose_change; nothing changes until the user approves."
                  + ("" if key == "qa" else " " + ASK_RULE) + "\n\n" + context,
        tools=tools, llm=llm, max_iter=15,
    )


def cad_note(out_dir) -> str:
    return (f"FreeCAD is connected. The staging folder is {out_dir}; it mirrors the Project root, so "
            "save parts as e.g. mechanical/<part>.FCStd, mechanical/<part>.stl and mechanical/<part>.step "
            "relative to it (Python code already runs there). Paths outside it are refused.")


def kicad_note(out_dir) -> str:
    return (f"KiCad is available. The staging folder is {out_dir}; it mirrors the Project root and is the "
            "KiCad server's working folder, so create and save projects as e.g. pcb/<name>.kicad_pro, "
            "pcb/<name>.kicad_sch and pcb/<name>.kicad_pcb relative to it. Paths outside it are refused.")


def qa_task(changes: list[dict], gate: str | None = None) -> str:
    listing = json.dumps([{k: c[k] for k in ("path", "action")} for c in changes])
    return ("Review the Change Set the Crew has just proposed. Staged files: " + listing +
            ". Read the current Project files as needed; the proposed diffs are:\n\n" +
            "\n\n".join(f"{c['path']} ({c['action']}):\n{c.get('diff') or '(binary)'}" + _check(c) for c in changes) +
            (f"\n\nDeterministic checks (kicad-cli ERC/DRC, firmware compile):\n{gate}" if gate else ""))


def _check(c: dict) -> str:
    chk = c.get("check")
    if not chk:
        return ""
    return "\nParametric check: " + ("pass" if chk["ok"] else "FAIL - " + "; ".join(chk["problems"]))
