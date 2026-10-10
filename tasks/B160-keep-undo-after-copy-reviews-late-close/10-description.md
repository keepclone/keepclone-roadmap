# Keep Undo in the editor when the copy review closes the same note late

# Abstract

The copy review screen opens the notes it shows and closes them when it
goes, and a read it started just before going closes its note a moment
later. If an editor has opened the same note in between, that late close
ends the editor's session: Undo is emptied and greys out on a note the
person is typing in, with nothing said. Nothing written is lost, only
the undo history.

# Context

Found in `B155`'s preparation, 2026-09-26 (its `30-plan.md`, "Findings
(to file, not to fix here)"): "The copy review's late `CloseNote`
closes a session an editor opened meanwhile on the same note: the
editor loses its undo stack and carets and the keystroke that meets
`NoteNotOpen`."

## The path, at 1de4f4ee

```yaml
mobile/lib/sync/copy_review_screen.dart:
  122-131   dispose: unawaited(_close(id)) for every id in _opened
  133-139   _close: closeNote, any throw swallowed
  175-191   _readNote: openNote; if !mounted -> await _close(noteId),
            return null ("A note opened after the screen went is
            closed here") - the late close. _opened takes the id only
            once the open has answered
  112-120   _onEvent: a remote NoteChanged on either note reads again,
            which opens again; the review closes once
core/crates/keepclone-core/src/application/editor.rs:
  166-186   open_note: "there is no reference count, so one CloseNote
            closes it and a second screen holding the note opens it
            again"
  188-201   close_note: drops the held carets and the view log, then
            the account's session (its undo stack)
core/doc/architecture/application-api.md:
  1210-1213 "There is no reference count under it: one CloseNote
            closes the session, and a second screen still holding the
            note gets NoteNotOpen and opens it again."
```

The order that loses the session:

```text
SD  the review goes while its open is out; commands run in send order

  review   OpenNote(X)        sent; its answer is still out
  review   dispose            closes what _opened holds; X is not there
  editor   OpenNote(X)        the session is already open: Done
  review   (open answers)     !mounted -> CloseNote(X)
  core     CloseNote(X)       the editor's session, undo and carets go
```

The contract is kept: the editor opens the note again and goes on.
What it costs is what the session held: undo is empty afterwards, and
a caret the core was holding for the editor is gone. The person sees
Undo grey out on a note they were typing in, with nothing said.

## Why B155 does not fix it

`B155` weighed a reference count and chose a view floor instead. Its
"alternative: both, the count keeping the editor's undo stack across
the review's late close; filed as a finding instead" is this task.

## Decided in preparation (open to veto)

- Decided: the fix lives in the copy review alone, and the core's
  contract does not change. The review closes, as it goes, every note
  it has sent `OpenNote` for, the answer still out included, and never
  closes one later. Commands are answered in the order they were sent
  (ADR-0038), and `BridgeCoreClient` hands the core one lane command
  at a time, so that close runs after the review's own open and before
  anything another screen sends afterwards. A holder count in the core
  and a holder registry in the shell were weighed and rejected
  (`30-plan.md`, "Open to veto").
- Decided: `Start`'s close of every session is out of scope. It means
  the shell restarted the core and knows no session any more, and
  application-api.md, "What `Start` does to a session", already names
  the loss.

## Google Keep

Keep's note editor has Undo and Redo, and the history lasts while that
editor is open. Keep has no copy review: it shows no kept copy beside
a note. On a phone it shows one note editor at a time, so no other
screen of Keep acts on a note while its editor is open. Guess, not
checked: Keep never empties an open editor's history because of
another screen.

## Milestone

v2.1. Nothing written is lost (closing seals); what goes is undo and
carets, and only when a review and an editor overlap on one note
within one read's time. The old client had no core session to lose,
so no version-1 behaviour is missing.

# Goal

An editor open on a note keeps its undo stack and its carets when the
copy review, gone or going, has opened the same note: the review sends
no `CloseNote` after it has gone.

# Acceptance Criteria

- A test drives the order: the review sends `OpenNote` for a note, the
  review goes before that open answers, a second screen opens the same
  note, then the review's open answers. The second screen's session is
  still held afterwards. It fails at the base.
- The copy review still leaves no session open when no one else holds
  the note, a note whose open was still out when it went included.
  Tested.
- `mobile/doc/architecture/sync.md` says when the review closes what it
  opened and why the order holds; the core's contract and
  `core/doc/architecture/application-api.md` are unchanged.
- The mobile gates are clean.

# Evidence

- `B155`'s `30-plan.md`, "Findings (to file, not to fix here)", first
  item, and its `10-description.md`, "Decided in preparation" (the
  reference count as the alternative).
- The lines above, read at 1de4f4ee; the order was not driven on a
  device.
