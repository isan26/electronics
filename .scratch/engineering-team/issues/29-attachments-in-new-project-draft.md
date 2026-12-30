# 29: Attachments in a new-Project draft

**What to build:** Attachments work in the first Session of a new Project:
- **Before the Project exists** they are stored in the draft's temporary area.
- **On approving the scaffold** they move into the new Project's `.crew/attachments/<session id>/`, and stay shown and openable in that Session.
- **On rejecting or abandoning the draft** its Attachments are deleted with it.

See the spec: `.scratch/engineering-team/spec-ui-polish-attachments.md`, stories 59 and 60.

**Blocked by:** 25 (Attach files to a message).

**Status:** resolved

- [x] Uploads in a new-Project Session are stored in the draft's temporary area and served from there.
- [x] Adopting the scaffold moves them into the Project's attachments folder. The Session's Attachment records and the read endpoint keep working afterwards.
- [x] Rejecting or abandoning the draft deletes them.
- [x] Offline API tests cover the move on adoption and the drop on reject.
- [x] All tests pass.

## Comments

**Decisions**

- **Where they live.** `ScaffoldWorkspace` owns the draft's Attachment folder, `attachments_dir`
  (`tempfile.mkdtemp(prefix="engineering-team-attach-")`), next to `staging_dir` and not inside it,
  because a cleared Change Set removes `staging_dir`. `create_new_project_session` builds the draft's
  `AttachmentStore` on it. `discard()` removes both folders.
- **Adoption.** `_adopt` moves the folder to `<project>/.crew/attachments/<session id>/` with
  `ws.adopt_attachments(...)` *before* `ws.discard()` and `_build(rec)`. The store `_build` makes
  points at that folder, so the records the messages carry (replayed with `attachments=`) and the
  read endpoint keep working. The Lead keeps reading them, and they survive a restart.
- **Reject.** `_decide` gains an `on_rejected` callback, `_drop_draft_attachments`. For a draft
  it deletes the Attachment folder and takes the records off the draft's messages, so the view shows
  no dead chips and the Lead's prompt doesn't list missing files. Their ids then get 422 if sent again.
  It also leaves the Lead a note: "the user's Attachments (a, b) were dropped with the rejected scaffold;
  ask the user to attach them again". The draft Session goes on, and new uploads work: the store
  recreates the folder.
- **Abandon.** Nothing in the app tells it a draft was abandoned: drafts exist only in memory and
  there is no endpoint to close one. So a draft still without a Project when the app stops counts as
  abandoned. The app's FastAPI lifespan shutdown calls `discard()` on every draft, which removes its
  staged scaffold and its Attachments. A killed process (SIGKILL) still leaves its temp folders
  behind.
- **Not done (frontend).** After a reject, the chips already on screen in the open page stay until
  it reloads, and opening one gives 404. The `change_set_rejected` event doesn't say that
  Attachments were dropped.

**Tests.** `tests/test_draft_attachments.py` has 5 tests at the Web API seam. The system temp folder
is redirected to the test's folder through `tempfile.tempdir`, so the tests can look at what is stored there:
- a draft upload is stored in the temp area, not under the Projects root, and is served from there;
- approving the scaffold moves the files (none are left in temp), and the records, the read
  endpoint and the Lead's prompt keep working;
- they survive a restart;
- rejecting deletes them: 404, no records in the view, 422 when sent again, and the Lead is told;
  a later upload works;
- app shutdown removes an abandoned draft's temp folders.

The first test already passed with ticket 25's code and is kept to pin that behaviour.
`uv run pytest`: 126 passed.
