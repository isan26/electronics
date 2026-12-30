# 27: Specialists get the Attachments their Assignment names

**What to build:** Each Specialist gets only the context it needs:
- **Naming files.** When the Lead delegates, it can name which Session Attachments the Assignment needs. Only those are attached to the Specialist's kickoff: PDFs and images natively, text inline. Earlier Attachments in the Session can be named too ("the datasheet I sent earlier").
- **Unknown names.** These are reported back to the Lead.
- **In the Crew panel.** Each Assignment shows which Attachments it received.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 48 and 51–53, and "Attachments: passing them to the Crew" (delegate tool, Assignment events).

**Blocked by:** 26 (PDFs and images seen natively).

**Status:** ready-for-agent

- [ ] The delegate tool takes an optional list of Attachment names. Unknown names are reported back to the Lead, not silently dropped.
- [ ] A delegated Assignment's kickoff gets only the named Attachments. A test asserts that an un-named one is absent.
- [ ] Assignment events and saved Assignments carry the received Attachment names, and the Crew panel lists them, including in reopened Sessions.
- [ ] The frontend builds, lint passes and all tests pass.
- [ ] Before/after headless-Chrome screenshots, light and dark, of the views this ticket changes, taken against the demo server and reviewed against the mockups. Where they were saved and what the review found are recorded in this ticket's comments.
