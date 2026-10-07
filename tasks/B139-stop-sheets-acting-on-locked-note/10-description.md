# Stop label and colour sheets acting on a locked note

# Abstract

When the app's core can no longer read the open note, the editor locks
and says why, but a label or colour sheet already open over it stays up.
The label sheet can still add labels to the note, and the colour sheet
ignores taps without a word while it hides the editor's message. A sheet
open over a locked editor should do nothing the editor refuses, and
should not hide why.

# Context

## At 688e613c (re-read in preparation, after B142, B152 and B156)

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  286-304 _followTheLock: unfocus, close the strip, say it once;
    every route above the editor is left where it is
  261-284 _closeOnceGone: the gone close pops every route above the
    editor first (popUntil) - the shape the lock does not take
  476-509 _openLabels: checks the lock before it opens the sheet, then
    openLabelSheet(core: widget.core, run: _sendEach); the sheet writes
    over the screen's client, not the session's
  1070-1085 _sendEach: runs each write straight at that client
  779-788 _openColours: onChosen: unawaited(_editor.setColour(colour))
mobile/lib/notes/editor/open_note_editor.dart:
  2122-2142 _changed: `if (unreadable) return _readRefusal;` - a pick
    from a sheet left open over the lock is not sent, and nothing reads
    the answer for a colour
mobile/lib/notes/editor/note_pictures.dart:77-104 openPictureViewer:
  a page, not a sheet; onRemove is null while the note takes no edits,
  so the viewer follows the lock on its own
mobile/test/notes/editor/note_editor_screen_test.dart:296
  "a colour picked in a sheet left open under the lock writes nothing"
  pins today's shape: the sheet stays, the tap is dropped
mobile/doc/architecture/editor.md, the lock's section:
  "A write the editor's session would send from a sheet left open when
  the lock landed - a colour from the palette - is not sent ... The
  label sheet writes over the screen's client (above) and does not."
```

Still real after B156: the colour sheet no longer writes, but its tap
is silent and the lock's snackbar is under the modal sheet; the label
sheet still writes, over the screen's client.

What each sheet does once the lock lands:

```yaml
label sheet:
  the account closed (NoAccount): the write is refused and the sheet
    says so in its own line. Nothing is lost.
  a storage fault (Internal) on the editor's read: the write can
    succeed, on a note the editor says it can no longer read.
colour sheet:
  every tap is dropped by _changed and nothing is said. The lock's
  snackbar is on the editor's Scaffold, under the modal sheet.
```

This is bounded: nothing is lost that the person could not see, and
back still leaves. But a sheet left open over the lock should not do
anything the editor refuses, and it should not hide why.

Google Keep has no counterpart: its local write does not fail, so no
lock exists to compare against. The reference is the editor's own rule
since B142: a lock is said, and nothing shown after it contradicts it.

`B096` is the same "snackbar under the sheet" problem for the list's
colour sheet; it touches only the list's files. `B159` (the More sheet
opening after its own read locked the editor) is a neighbour this task
does not cover: that sheet opens after the lock, not before it.

Decided in preparation, by default (open to veto, `30-plan.md`): the
lock closes every sheet, dialog and menu open over the editor, as the
gone close does, and then says its sentence where it can be seen. The
picture viewer, a page, stays: a locked note's pictures are still
opened to be looked at, and the viewer already offers no Remove on a
locked note.

# Goal

When the editor locks, no sheet open over it stays up to write to the
note, and the person sees why the editor is locked.

# Acceptance Criteria

- With the label sheet open, a lock that lands closes the sheet, and no
  label write reaches the core after the lock. Tested, and red at the
  base.
- With the colour sheet open, a lock that lands closes the sheet and
  leaves the lock's sentence on screen with nothing over it. Tested,
  and red at the base.
- A lock because the account closed (`NoAccount`) closes an open sheet
  the same way and says the signed-out sentence. Tested.
- With the picture viewer open, a lock that lands leaves the viewer up.
  Tested.
- `mobile/doc/architecture/editor.md` says what the lock does to what
  is open over the editor.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- The label sheet: found in `B133`'s execution and review (2026-09-25).
- The colour sheet: found in `B133`'s review (2026-09-25).
- Re-read at 688e613c in preparation (the lines above); not seen on a
  device.
- `B096`: the list's colour sheet hides a refusal the same way.
