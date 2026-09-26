# Refuse a keystroke drawn before its note was closed and opened again, whatever view it names

# Abstract

The core numbers the views of an open note from a log it keeps per
session. Closing the note drops the log; opening it again inserts a
fresh one at view 0. A shell still drawing the note from before the
close, whose view is also 0 (the ordinary case: its own typing does not
move the view), is then taken as current, and a keystroke it sends
between the reopen and its read is applied **unrebased** against a
document a pass may have moved while the note was closed. `B151` fixed
the same shape for a fork reset (`ViewLog::restart`: the count runs
on); this is the neighbour that fix does not claim.

# Context

## The path, at ebeff18

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  63-82    open_note: `if !held { logs.insert(note_id, ViewLog::default()) }`
           - "there is no reference count, so one CloseNote closes it and
             a second screen holding the note opens it again"
  86-94    close_note: `logs.remove(note_id)`
  140-170  edit: `!holds(view)` refuses; holds(0) is true on a fresh log
  393-395  log_of: `entry(..).or_default()`, the same fresh log
core/crates/keepclone-core/src/application/view_log.rs:
  73-82    holds / is_current
  113-128  restart: B151's in-place restart, reached only from
           forget_reset_views
core/crates/keepclone-core/src/account/notes.rs:
  455-480  refresh_open_notes walks open notes only: a pass that moves a
           closed note raises no NoteChanged for it
mobile/lib/sync/copy_review_screen.dart:
  110-124  dispose closes every note it opened, the copy and the note
  164-179  _readNote: OpenNote, then Note; the editor's session is the
           same session (held), so dispose closes the editor's too
mobile/lib/notes/editor/open_note_editor.dart:
  768-800  the reconcile: on NoteNotOpen it sends OpenNote, then reads;
           keystrokes typed meanwhile are sent unawaited, naming the
           drawn view
```

## The sequence

```text
SD  editor (view 0)      copy review         core                  pass
    |-- OpenNote n ------------------------->| log n: view 0
    |                    |-- OpenNote n ---->| held: log kept
    |                    |-- dispose: CloseNote n -->| log n dropped
    |                                         |<-- pull moves n (closed:
    |                                         |    no NoteChanged)
    |-- Edit(n, v0) ------------------------->| NoteNotOpen
    |-- reconcile: OpenNote n --------------->| log n: fresh, view 0
    |-- Edit(n, v0, at 12) ------------------>| holds(0), current:
    |                                         | applied at 12 in the
    |                                         | moved text, unrebased
    |-- Note n ------------------------------>| the read, too late
```

What a person sees is `B151`'s: a character inside another device's
words, or a backspace taking a character nobody here saw, written into
the note and synced everywhere. Keep never places text somewhere the
person did not type it.

The copy review is the one path found that closes a session another
screen holds; it is reached from a fork notice, often with the editor
of that very note underneath. After a fork reset `B151` leaves the
editor's view above 0, so a reset note is refused as it should be; the
case left is an editor drawn at view 0 (the copy, or a note whose fork
was read before the editor opened) with a remote change landing in the
window between the review's close and the editor's reopen.

## Placement: v2.0, after B151 (the filer's judgement)

The outcome is `B151`'s class, misplaced or deleted text in a version
the person never saw, which is the data half of the v2.0 rule; the race
is one the shell composes itself, from two screens it ships. Against:
three coincidences (the review over a live editor of the same note, a
remote change in the closed window, a keystroke in the reopen's gap),
rarer than `B151`'s. The fix is small either way. Alternative: v2.1
beside `B152`.

## Fix shapes (not decided)

```yaml
view_floor (core):
  one counter for the process: a log opened or restarted starts one past
  the highest view any log has issued, so no number is ever reused and
  every view drawn before a close fails `holds`. Subsumes B151's
  restart; no message changes. Cost: a u32 per process; the shell's
  first read after the reopen names the new number already
reference_count (core, maybe shell):
  OpenNote counts holders and CloseNote releases one, so the review's
  close leaves the editor's session and log alone. Cost: every opener
  must close exactly once (T082 pins the editor's), a leaked count holds
  a session for the process's life, and close_every_editor must reset
  it; it also changes ADR-level wording in application-api.md ("no
  reference count")
```

The floor answers any reopen, whoever closed; the count answers only a
second holder's close and keeps the undo stack the editor would
otherwise lose. They are not exclusive.

## Neighbours

- `B151` (done, ebeff18): the fork-reset case; its restart would fold
  into a floor.
- `B152`: after this, the keystrokes in the gap are refused and repaint
  away with the rest, as after a reset; the lesser loss.
- `T082`: pins that the editor sends `CloseNote` once, which a reference
  count would depend on.
- `B150`: the copy review restoring a trashed original; same screen, no
  conflict.

## Open questions

- Floor, count, or both?
- v2.0 (as placed) or v2.1?

# Goal

An operation named against any view the core issued before its note was
closed is refused with `ViewOutOfDate`, whatever number it names, and
writes nothing; a screen closing a session another screen holds cannot
make the other's stale view current.

# Acceptance Criteria

- A core test through the application API: open a note, read it (view
  0), close and open it again, move it with a pulled change, then send
  an `InsertText` and a `Backspace` against view 0: both refused with
  `ViewOutOfDate`, the note unchanged by them. Red at ebeff18.
- After a read, the view it answers is applied where it was typed.
- `B151`'s reset tests still pass.
- `open_note`'s doc comment and the view log's paragraph in
  `core/doc/architecture/application-api.md` say what a reopen does to
  earlier views.
- The core gate in `core/CLAUDE.md` is clean (and the mobile gate, if a
  reference count reaches the shell).

# Evidence

- `core/crates/keepclone-core/src/application/editor.rs:63-94, 140-170,
  393-395` (at ebeff18)
- `core/crates/keepclone-core/src/application/view_log.rs:73-128`
- `mobile/lib/sync/copy_review_screen.dart:110-179`
- `mobile/lib/notes/editor/open_note_editor.dart:768-800`
- Found in `B151`'s review, 2026-09-26
