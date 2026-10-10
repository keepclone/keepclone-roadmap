# Drop an open note's change record when sync removes the note

# Abstract

For each open note the core keeps a short record of recent changes, so
it can place edits typed against an older screen. When a sync leaves an
open note unreadable (deleted for good, for example), the core ends the
note's editing session but keeps that record until the note is closed or
the app restarts. Nothing is lost or shown wrong, but it breaks the rule
that the record goes with the session.

# Context

Found in `B155`'s preparation, 2026-09-26 (its `30-plan.md`, "Findings
(to file, not to fix here)"), and filed again in its result: "A note
that no longer reads loses its session in the refresh but keeps its
view log in `Editors.logs` until the next `Start` or open."

Words used below:

```yaml
session:   the account's editing state for one open note (undo stack,
           typing step), in Account.open_notes
view log:  the facade's record of changes the screen has not drawn yet,
           one per open note (Editors.logs, a ViewLog)
view:      the number a read hands the screen; an edit names it
floor:     the number every new view log starts at (Editors.floor);
           raised past a log's views when the log is dropped, so no view
           number is issued twice for a note in a process (B155)
carets:    anchors the facade holds for the shell (Editors.held,
           .answered, .newest_held)
```

## What is left behind today, at 1de4f4ee

Two refresh paths drop a session the facade is not told about:

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  631-634  refresh_open_note: the row no longer reads (a tombstone, a
           purge) -> open_notes.remove, changed_open_notes.insert
  612-617  reopen_reset_note: a fork reset whose row will not read ->
           the same
core/crates/keepclone-core/src/application/editor.rs:
  69-73    Editors.logs: "It goes with the session: close_note drops
           one and close_every_editor drops them all"
  192-201  close_note: drops the carets, retires the log, then the
           account's close
  235-241  close_every_editor (Start): the same for every note
```

Left behind, all in memory, no stored row:

```yaml
the note's view log:   a few change entries, never read again
its carets:            up to two anchors into a document that is gone
the floor:             not raised for that log until it is dropped
```

What the person sees: nothing. The pass raises `NoteChanged`; the
editor's read answers `NoteNotOpen`, its reopen `NoSuchNote`, and the
screen closes and sends one `CloseNote`
(`mobile/lib/notes/editor/open_note_editor.dart`, `_goneForGood`),
which drops the log and the carets. Until that close: an edit, a read,
a caret hold or a mark query is refused `NoteNotOpen` before any log is
touched; a `ResolveCaret` spends its token and answers `NoteNotOpen`;
the next pass refreshes only held sessions and ignores the leftovers.
If the note reads again under the same id, `OpenNote` retires the old
log first (raising the floor), so no view number repeats.

So the leftovers outlive the close only when no screen sends it: a
screen gone before the pass, or a close that never reached the core
(`B153`'s stopped core). Then they stay until `Start` or the app ends.

Google Keep: a note deleted on another device leaves the open editor
once the change syncs, and Keep makes no copy of it (ADR-0013's
2026-09-26 entry). What this app shows is already settled there
(task `U016`) and does not change here.

Decided (defaults under a lead, open to veto in `30-plan.md`):

- The facade drops what `close_note` drops — the view log, raising the
  floor, and the carets — for every note whose session the account no
  longer holds, in the step that ended the session.
- It is one sweep after each step's refresh, not a list the account
  reports, so any path that ends a session is covered.
- A `ResolveCaret` naming a token of the removed note then answers
  `NoSuchAnchor`, as after a close, rather than `NoteNotOpen`. The
  shell treats both as one refusal.
- The shell keeps sending its one `CloseNote` for a gone note; only
  the two places that say that close drops the log are restated.
- No message or binding changes. ADR-0013, ADR-0024 and ADR-0043 hold
  as written: the session already ends in that step; this removes only
  facade state that serves no command.

## Milestone

v2.1: nothing is lost and nothing is shown wrong; the log is a few
entries that are never read again. No version-1 behaviour depends on
it.

# Goal

A note's view log and carets go when its session goes, whichever path
ends the session.

# Acceptance Criteria

- After a pass whose step ends the session of a note the facade has
  issued views and carets for, the facade holds no view log and no
  caret for that note, and the floor is past every view that log
  issued.
- The replies after that pass are unchanged for a read, an edit, an
  `OpenNote` and a `CloseNote` of the removed note.
- A note still held open keeps its view log, its carets and its views
  across the same pass.
- `core/doc/architecture/application-api.md` and
  `core/doc/architecture/sync.md` say the step drops the view log and
  the carets with the session. The shell's two places that say its
  `CloseNote` of a gone note is what drops them
  (`mobile/doc/architecture/editor.md`,
  `mobile/lib/notes/editor/open_note_editor.dart` on `_gone`) say
  instead that the step already did.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; `fvm dart format` and
  `fvm flutter analyze` are clean in `mobile/`.

# Evidence

- `B155`'s `30-plan.md`, "Findings (to file, not to fix here)", second
  item, and its `50-result.md`, "Findings to file".
- The lines above, read at 1de4f4ee.
