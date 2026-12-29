# 04: History, Memory and Sessions that survive restarts

**What to build:** Every turn of a **Session** is appended automatically to a markdown file in the Project's **History**, without asking me. At the end of each run, a short summarising step proposes updates to the Project's **Memory**, and they appear inside the **Change Set**, so Memory changes only when I approve. The Flow state is persisted, so I can restart the app and continue a Session. Each Project lists its past Sessions, and I can reopen one to read it. Only one Session per Project can be active; opening another shows it read-only.

**Blocked by:** 03 (Change Sets and approval)

**Status:** ready-for-agent

- [ ] Every user message and Crew reply is appended to a per-Session History file without approval
- [ ] Proposed Memory updates appear in the Change Set; Memory is unchanged after a rejection
- [ ] A Session continues where it left off after the app restarts, including one waiting on approval
- [ ] Past Sessions are listed per Project and can be reopened
- [ ] A second Session on a Project with an active Session opens read-only and can't send messages
- [ ] The picker's last Session date reflects History
- [ ] API tests cover each criterion with the stub LLM
