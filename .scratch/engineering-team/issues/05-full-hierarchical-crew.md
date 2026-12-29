# 05: The full hierarchical Crew

**What to build:** The Crew becomes hierarchical. The **Lead** manages six **Specialists** (electronics, firmware, research, mechanical, PCB and QA) and involves only the ones a request needs. By default the Lead, electronics, firmware and PCB use Opus, and research, mechanical and QA use Sonnet; each can be overridden from config. The research Specialist gets Anthropic web search and a page and datasheet fetcher. The chat shows which Specialist is working and which tools it is calling. All Specialists share the read-only tools, `propose_change` and the path guard.

**Blocked by:** 02 (Chatting with the Lead about a Project)

**Status:** resolved

- [x] The Lead and six Specialists are defined with clear roles; QA runs last on any run that produced changes
- [x] Per-agent models come from config, with the defaults above
- [x] The research Specialist can search the web and fetch pages
- [x] AG-UI events show which Specialist is active, and the UI displays it alongside the tool calls
- [x] The path guard applies to every Specialist's tools
- [x] API tests with the stub LLM show that a request needing one Specialist runs only that Specialist (plus QA if there are changes)

## Comments

Implemented in `engineering_team/crew.py` + `session.py`. The Lead delegates through a `delegate_to_specialist` tool rather than CrewAI's `Process.hierarchical`, because crewai 1.15 refuses a manager agent with tools ("Manager agent should not have tools") and the Lead must still read files and propose changes. Each Specialist runs only when delegated to; after the Lead finishes, QA runs if the Change Set is non-empty and its verdict is appended to the reply. Every agent of a run is registered with the path guard. Models come from `ENGINEERING_TEAM_MODEL_<AGENT>` (replacing ticket 02's `ENGINEERING_TEAM_LEAD_MODEL`); the Memory summariser uses the Lead's model. Research gets `web_search` (one Anthropic Messages call with the server-side `web_search_20250305` tool) and `fetch_page` (httpx; HTML to text; PDFs need `pypdf`, which is not a dependency). The UI shows the active agent from AG-UI STEP events and tags each tool call with its agent. Also fixed a flaky Session-ordering test (created timestamps now have microseconds).
