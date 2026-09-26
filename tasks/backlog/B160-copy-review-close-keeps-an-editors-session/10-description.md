# Keep an editor's session when the copy review closes the same note late

# Abstract

The copy review opens the notes it shows and closes them when it goes.
A read it started just before it went finishes later and closes what
it opened then, with one `CloseNote`. If an editor has opened the same
note in the meantime, that close ends the editor's session: the core
keeps one session per note and no count of who holds it. The editor
loses its undo stack and its carets in the core, and its next
keystroke meets `NoteNotOpen`. `B155` makes that keystroke safe (a
process-wide view floor, so nothing is applied at a stale view); it
does not keep the session, and left this as a finding.

# Context

Found in `B155`'s preparation, 2026-09-26 (its `30-plan.md`, "Findings
(to file, not to fix here)"): "The copy review's late `CloseNote`
closes a session an editor opened meanwhile on the same note: the
editor loses its undo stack and carets and the keystroke that meets
`NoteNotOpen`."

## The path, at 2ad2b39b

```yaml
mobile/lib/sync/copy_review_screen.dart:
  109-117   dispose: unawaited(_close(id)) for every id in _opened
  119-125   _close: closeNote, any throw swallowed
  165-178   _readNote: openNote; if !mounted -> await _close(noteId),
            return null ("A note opened after the screen went is
            closed here") - the late close
  99-106    _onEvent: a remote NoteChanged on either note reads again,
            which opens again; the review closes once
core/crates/keepclone-core/src/application/editor.rs:
  64-81     open_note: "there is no reference count, so one CloseNote
            closes it and a second screen holding the note opens it
            again"
  86-93     close_note: drops the held carets and the view log, then
            the account's session (its undo stack)
core/doc/architecture/application-api.md:
  731-734   "There is no reference count under it: one CloseNote
            closes the session, and a second screen still holding the
            note gets NoteNotOpen and opens it again."
```

The contract is kept: the editor opens the note again and goes on.
What it costs is what the session held: undo is empty afterwards, and
a caret the core was holding for the editor is gone. The person sees
Undo grey out on a note they were typing in, with nothing said.

## Why B155 does not fix it

`B155` weighed a reference count and chose a view floor instead: the
floor answers any reopen whoever closed, is one number and no message
change, while a count needs every opener balanced (the review opens on
every remote `NoteChanged` and closes once) and changes the contract
above. Its "alternative: both, the count keeping the editor's undo
stack across the review's late close; filed as a finding instead" is
this task.

## Open questions

- Where the fix lives:
  - **a holder count in the core**: `OpenNote` counts, `CloseNote`
    counts down, the session ends at zero. Changes the
    application-api.md contract and needs the review's opens balanced
    (one close per open, or an open that does not count twice for one
    holder).
  - **in the shell**: the review does not close a note another screen
    holds, or closes only what it opened and nobody reopened. Keeps
    the core's contract; needs the shell to know who holds what.
- Whether `Start`'s close of every session (`close_every_editor`) is
  in scope: it is the same loss for a different reason, and the
  contract already names it.

## Milestone

v2.1. Nothing written is lost (closing seals); what goes is undo and
carets, and only when a review and an editor overlap on one note
within one read's time. The old client had no core session to lose,
so no version-1 behaviour is missing.

# Goal

An editor open on a note keeps its undo stack and its carets when the
copy review, gone or going, closes the same note.

# Acceptance Criteria

- A test drives the order: the review's read opens the note, the
  review goes, an editor opens the same note, the review's late close
  runs; the editor's undo stack and held carets are still there
  afterwards. It fails at the base.
- The copy review still leaves no session open when no one else holds
  the note. Tested.
- If the core's contract changes, `core/doc/architecture/
  application-api.md` says the new rule and why; if the shell carries
  it, `mobile/doc/architecture/sync.md` says where.
- The gates of each component touched are clean.

# Evidence

- `B155`'s `30-plan.md`, "Findings (to file, not to fix here)", first
  item, and its `10-description.md`, "Decided in preparation" (the
  reference count as the alternative).
- The lines above, read at 2ad2b39b; the order was not driven on a
  device.
