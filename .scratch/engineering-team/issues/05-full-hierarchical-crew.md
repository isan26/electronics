# 05: The full hierarchical Crew

**What to build:** The Crew becomes hierarchical. The **Lead** manages six **Specialists** (electronics, firmware, research, mechanical, PCB and QA) and involves only the ones a request needs. By default the Lead, electronics, firmware and PCB use Opus, and research, mechanical and QA use Sonnet; each can be overridden from config. The research Specialist gets Anthropic web search and a page and datasheet fetcher. The chat shows which Specialist is working and which tools it is calling. All Specialists share the read-only tools, `propose_change` and the path guard.

**Blocked by:** 02 (Chatting with the Lead about a Project)

**Status:** ready-for-agent

- [ ] The Lead and six Specialists are defined with clear roles; QA runs last on any run that produced changes
- [ ] Per-agent models come from config, with the defaults above
- [ ] The research Specialist can search the web and fetch pages
- [ ] AG-UI events show which Specialist is active, and the UI displays it alongside the tool calls
- [ ] The path guard applies to every Specialist's tools
- [ ] API tests with the stub LLM show that a request needing one Specialist runs only that Specialist (plus QA if there are changes)
