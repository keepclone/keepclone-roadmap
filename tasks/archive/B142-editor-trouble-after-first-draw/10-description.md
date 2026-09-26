# Say it when the editor meets trouble after the note is drawn

# Abstract

Once a note is on screen, the editor handles a refusal from the core
through the lock, the trash lock or the gone close. It does not handle
the other kind of failure: the core not answering at all
(`CoreUnavailable`), or answering with a reply the command cannot have
(`CoreAnsweredOtherwise`). A keystroke's, a caret hold's or a
reconcile's failure is stored in a field nothing draws; a button's
(pin, undo, a mark, a checklist move) escapes as an uncaught async
error. Either way the person keeps typing into a core that is not
taking it, and nothing tells them.

# Context

## At e185e52

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  255-259 trouble: "trouble after the note is drawn is kept here and
    drawn nowhere yet"
  273-290 open: before the first draw, trouble -> _CouldNotOpen (drawn)
  566-583 _sendEdit: a keystroke's failure -> _afterFailure (971-978)
    -> _trouble, _notify; nothing else
  644-650 _holdFailed: a HoldCaret's failure -> _afterFailure, the same
  744-748 the reconcile (OpenNote, Note, ResolveCaret): on Object ->
    _trouble, _notify
  236 acceptsEdits does not read _trouble: edits go on
  1545-1567 _operation (checklist ops, marks, headings), 1657-1674
    _rewind (undo, redo), 1679-1689 _changed (pin, archive, colour,
    labels, restore), 1519-1541 refresh: catch CoreRefused only; any
    other failure escapes to the screen's unawaited call, uncaught
  1504-1513 readAgain: escapes to the more sheet, which never opens
  1477-1483 labelsOnFile: escapes to the screen's _loadLabels, whose
    _askingForLabels then stays true: the `#` picker never loads again
  1614-1646 _picture: escapes to attach_pictures.dart:54-57 and
    note_pictures.dart:104-110, which log it severe and say the
    picture's sentence; edits go on
mobile/lib/notes/editor/note_editor_screen.dart:
  493-494 _couldNotOpen = !isOpen && (trouble != null || unreadable):
    the only reader of trouble, false once the note is drawn
```

It does not loop: nothing asks again after a failure. What happens is
silence. `CoreUnavailable` after the draw is not transient: `Stopped`
says the actor's thread is gone, every later command answers the same
(`BridgeCoreClient`'s queue moves on), and nothing in the shell starts
the core again (two `start()` calls would, `B047`). So every character
typed after it is lost, and the person is not told.

## Keep and the old client

Keep never shows an error inside the editor: its local write does not
fail, and the network is its sync icon's to speak about. The core not
answering is not the network here — it is the local write failing,
which Keep has no counterpart for short of the app crashing. The old
client's editor logged a failed local write at severe and said nothing
(`frontend/lib/notes/domain/editor_session.dart:397-409`); a picture
that could not be kept was counted and said
(`frontend/lib/notes/presentation/note_editor/attach_pictures.dart`).

## Decided (defaults open to veto; `30-plan.md` lists each)

- **After the draw, a failure of the editor's own asks that is not a
  refusal locks the editor in place and says why** — the lock `B133`
  put on a refusal no read cures, one mechanism for both: no edit is
  taken, no reconcile runs, the fields are put back, the sentence is
  said once and again on a tap. Back is the way out; reopening the note
  is the retry (before the draw, "This note could not be opened." with
  Try again is unchanged). Saying it once and taking edits would hand
  every later keystroke to a core that is gone.
- **Which asks:** a keystroke or caret move (`Edit`), the reconcile's
  reads, a repaint's read, the more sheet's read, the `#` picker's
  labels read, and every button act (`_operation`, `_rewind`,
  `_changed`). Not a caret hold (it carries nothing written: logged
  once, nothing locked), not a picture (already said per picture; the
  next act locks), not the ways out (`leave`, `trashIt`,
  `deleteForever`: a finding, after `B132`).
- **Not this task:** a command that never answers (a hung actor holds
  every later command in `BridgeCoreClient`'s queue; nothing fails, so
  there is nothing to catch) is `B047`'s and `T052`'s. The sync
  status's escalation is `U015`'s; the editor's lock reports nothing
  to it.

`T063` shares one trouble widget across the list and `F120`'s screens;
the editor's lock is a sentence, not that widget, and is not affected.

# Goal

After the note is drawn, trouble from the core is said to the person,
the editor stops taking what the core cannot keep, and what it does is
written down rather than an accident.

# Acceptance Criteria

- After the first draw, a keystroke whose `Edit` fails with
  `CoreUnavailable` locks the editor (no further edit is sent, the
  fields are read-only) and "The app could not reach its own core, so
  this note cannot be edited. What you typed last could not be kept."
  is on screen. A widget test drives it through the fake core and fails
  at the base.
- A reconcile whose read fails that way, or answers otherwise, locks
  it the same, without the second sentence. Tested.
- A button act (a pin, an undo, a mark, a checklist operation) failing
  that way locks it the same, and no error escapes the editor. Tested.
- A caret hold failing that way alone locks nothing and says nothing.
  Tested.
- A first read that failed and a Try again that answers leave an
  editor that takes edits (the existing test still passes).
- `trouble`'s doc says what it does in place of "drawn nowhere yet",
  and `mobile/doc/architecture/editor.md`'s lock section names the
  second cause.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- Found in `B133`'s preparation (2026-09-25), at 26eabe0; re-read at
  e185e52 in this preparation (lines above).
- `B133`'s `50-result.md`, finding "after_draw_trouble_drawn_nowhere".
- `core/bindings/flutter/src/api.rs:130-143` (`CoreUnavailableKind`),
  `mobile/lib/core/bridge_core_client.dart` (the queue), `B047`.
