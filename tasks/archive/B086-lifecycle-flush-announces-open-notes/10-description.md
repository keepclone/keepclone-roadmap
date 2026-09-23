# A lifecycle flush announces its open-note news only at the next pass

# Abstract

A lifecycle flush refreshes open notes, but `shell_lifecycle` raises
only view and status events; `NoteChanged` for what it pulled waits for
the next pass, and an open editor stays stale until then. A flush that
reset an open note also leaves the editor's old view numbers answerable
until that pass.

# Context

```yaml
core/crates/keepclone-core/src/application/sync.rs:190-213
  shell_lifecycle: Background / GoingAway flush, then reproject +
  restate; no changed_notes. Foreground runs no flush.
core/crates/keepclone-sync/src/pass.rs:147 exit_flush
  pulls (and refetches reset notes) only when the last pull is older
  than HORIZON - margin (60 days); then seals and pushes. It never
  downloads: the transfer runs beside it (ADR-0014 §7).
core/crates/keepclone-core/src/account/notes.rs:373 refresh_open_notes
  runs after every flush: marks an open note changed when an import
  applied, when a fork reset it, or when it was purged
core/crates/keepclone-core/src/application.rs:234, 263
  a pass raises changed_notes, which also forgets a reset note's view
  log (forget_reset_views), then notices, then status
core/crates/keepclone-core/src/application/sync.rs:273 transferred
  already raises changed_notes (F125, e9f2ba1)
```

The marks are kept, so the next pass announces them; on `Foreground` a
pass is due at once. The gap is the window between a flush and that
pass — a shell that sends `Background` or `GoingAway` and stays open
(sync.rs:200-202). `F142` (ready) found it. No design reason left it
out: F109's review listed it beside `transfer()` (backlog `T031`,
"`shell_lifecycle()` does not call `changed_notes()`"), and F125 closed
only the transfer half. This task closes the other; T031's line is
struck when it lands.

`F142` announces a flush's label moves at the next pass and does not
touch `shell_lifecycle`; the two are independent.

# Goal

A lifecycle flush raises `NoteChanged { Remote }` for every open note
it moved, where a pass raises it: after the views, before the status.

# Acceptance Criteria

- A flush that pulls an edit to an open note raises `NoteChanged`
  (origin Remote) for it, after every `ViewChanged` and before
  `StatusChanged`; for `Background` and `GoingAway` alike.
- A flush that moved no open note raises no `NoteChanged`.
- The pass after such a flush does not raise it again for the same
  change.
- After a flush that reset an open note, an edit naming a view drawn
  before the reset is refused `ViewOutOfDate` and writes nothing.
- The flush raises no `NoticeRaised`, `AttachmentsArrived` or
  `LabelsChanged` (the plan's "open to veto" says why).
- `application-api.md`'s events section says a flush raises
  `NoteChanged`, and in what order.
- `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `sync.rs:210-212`; `notes.rs:373-398`; `application.rs:246-249`
- `pass.rs:147-165` (which flushes pull); `sync.md` "The exit flush"
- `F142`'s `30-plan.md` (a flush's labels wait for the next pass)
- `T031`, the F109-review entry; `e9f2ba1` (the transfer half)
- `tests/application_view.rs:796` — the reset fixture a flush reaches
