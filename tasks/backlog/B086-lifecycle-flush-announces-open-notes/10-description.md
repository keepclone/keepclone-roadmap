# A lifecycle flush announces its open-note news only at the next pass

# Abstract

A lifecycle flush refreshes open notes, but `shell_lifecycle` raises
only view and status events; `NoteChanged` for what it pulled waits for
the next pass, and an open editor stays stale until then.

# Context

```yaml
core/crates/keepclone-core/src/application/sync.rs:190-213
  shell_lifecycle: flush, then reproject + restate; no changed_notes
core/crates/keepclone-core/src/account.rs:279-283
  flush_on_exit -> refresh_open_notes (marks changed_open_notes)
core/crates/keepclone-core/src/application.rs:246-249, 263-270
  a pass raises changed_notes (and raise_notices) after reproject
core/crates/keepclone-core/src/application/sync.rs:273-281
  transferred: already raises changed_notes
```

The marks are kept, so the next pass announces them; on Foreground a
pass is due at once. The gap is a shell still showing an editor after
`Background`/`GoingAway` (sync.rs:200-202: "a shell that sends it and
then stays open"). `F142` (ready) found it; backlog `T031` lists the
same nit ("`shell_lifecycle()` does not call `changed_notes()`") with
an open question whether it wants its own task — this is that task.

Open: whether `raise_notices` also belongs on the flush.

# Goal

A lifecycle flush raises `NoteChanged` for every open note it moved,
in the same order a pass does.

# Acceptance Criteria

- A flush that pulls an edit to an open note raises `NoteChanged`
  (origin Remote) after the view events, before `StatusChanged`.
- A flush that moved no open note raises none.
- `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `sync.rs:210-212`; `account.rs:281`; `application.rs:248`
- `F142`'s `30-plan.md` (sync.rs:190 can pull); `T031` item at line 126
