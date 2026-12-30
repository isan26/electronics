# 29: Attachments in a new-Project draft

**What to build:** Attachments work in the first Session of a new Project:
- **Before the Project exists** they are stored in the draft's temporary area.
- **On approving the scaffold** they move into the new Project's `.crew/attachments/<session id>/`, and stay shown and openable in that Session.
- **On rejecting or abandoning the draft** its Attachments are deleted with it.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 59 and 60.

**Blocked by:** 25 (Attach files to a message).

**Status:** ready-for-agent

- [ ] Uploads in a new-Project Session are stored in the draft's temporary area and served from there.
- [ ] Adopting the scaffold moves them into the Project's attachments folder. The Session's Attachment records and the read endpoint keep working afterwards.
- [ ] Rejecting or abandoning the draft deletes them.
- [ ] Offline API tests cover the move on adoption and the drop on reject.
- [ ] All tests pass.
