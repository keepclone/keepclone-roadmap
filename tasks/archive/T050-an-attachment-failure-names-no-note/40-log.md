# Log — T050

## Preparation

Prepared under a lead, against main at f3c63e77.

- The filed defect is fixed on main. T031 (d79394cd) changed
  `bytes_reply` to map through `picture_failure`, so a refused
  `AttachmentBytes` builds no note-scoped failure. The note id is not
  in reach there: the command carries a content address, not a note.
- T031 did not add the test this task asked for. The missing picture
  is pinned (`application_editor.rs:1745`); a picture whose bytes do not
  open is not pinned through the command.
- T048 and B114 touched the picture's transfer and `TryPictureAgain`.
  `TryPictureAgain` maps through the list's `refusal()` and carries no
  note id.
- One empty note id is left: `CreateNote` (`application/notes.rs:28`).
  It reaches `NoSuchNote { note_id: "" }` only if reading another note
  while ranking the new one fails with `NoSuchNote`, which takes a
  defect. Mobile ignores the id on that path.
- Scope widened to it (V1 in `30-plan.md`); the fix keeps every message
  unchanged, so no binding regeneration.

## Execution

Under a lead, on `fix/T050-an-attachment-failure-names-no-note`, cut
from main at 2654b76c (the plan was written at f3c63e77).

Assumptions, checked on 2654b76c before the first edit:

- `refused(error, "")` only at `application/notes.rs:28`: held. A grep
  for `""` and `String::new()` under `application/` finds it and one
  label lookup in `application.rs:888` that is no note id.
- `bytes_reply` has three callers (`calls.rs:306`, `:330`, `:513`):
  held.
- No test asserts the shape of a `CreateNote` refusal: held. Every test
  sending it expects `NoteCreated` or ignores the reply.
- No test drives `AttachmentBytes` to `PictureUnreadable`: held. The
  match at `application_editor.rs:1799` is `AttachPicture`'s refusal.

Phase 2's bytes: the plan's two candidates were not needed. The test
support already has `device_with_a_newer_epoch`, a device of the same
account whose keyring holds an epoch 2. A picture it attaches and
uploads hashes to its address, and a device without epoch 2 downloads
it and cannot open it. No helper added.

The test's failure was shown by a mutation, reverted before the commit:
dropping `PictureUnreadable`'s arm from `picture_failure` makes it fail
with `Internal { message: "the picture cannot be drawn: the blob is
sealed under epoch 2, which this keyring does not hold" }`. The message
confirms the test reaches the download-then-open path.

Committed as `ee0047bd`, the branch tip.

After review: rebased onto main at 7f9cafa3 (D014, docs only), no
conflict; the tip is now `295fee67`. fmt, clippy, `cargo test
--no-fail-fast` (1754 passed, 0 failed, 58 ignored) and `cairn arch
check` clean again.

- 2026-10-09 lead: review round 1 at ee0047bd, exit accept, 0 blocking findings, 1 note (no test protects the CreateNote mapping; the result says so and the plan's V6 allows it), no RFC; the reviewer ran every probe itself and wrote nothing in the store. Reviewed in slot agent2 detached at the tip. Then rebased by the executor onto 7f9cafa3 with no conflict and the suite rerun; no new review. Accepted at 295fee67.
