# Keep a label or colour sheet left open over the editor's lock from writing, and say why

# Abstract

When the core stops reading the open note, `B133` locks the editor
where it stands and says why once. A label sheet or a colour sheet
that was already open over the editor stays up. The label sheet goes
on writing labels onto the note. The colour sheet's taps are refused
and nothing is said, and the lock's own sentence is drawn under the
sheet, so the person does not see it either.

# Context

## At 4c15ab2

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  272-284 _followTheLock: unfocus, close the strip, say it once;
    open sheets are left where they are
  251-265 _closeOnceGone: the gone close pops every route above the
    editor first (popUntil) - the shape the lock does not take
  431-456 _openLabels: checks the lock before it opens the sheet, then
    openLabelSheet(core: widget.core, run: _sendEach) (:438-443);
    the sheet writes over the screen's client, not the session's
  917-930 _sendEach: runs each write straight at that client
  717-723 _openColours: onChosen: unawaited(_editor.setColour(colour))
mobile/lib/notes/editor/open_note_editor.dart:
  1434-1436 setColour: await _changed(...), its answer dropped
  1661-1674 _changed: "A note that no longer reads is not written - a
    sheet left open over the lock still sends - and answers why";
    the answer is the refusal, which nothing reads for a colour
mobile/lib/notes/labels/open_label_sheet.dart:17-18:
  "[core] is the caller's own client, never a wrapped one"
mobile/lib/notes/colour/note_colour_sheet.dart:19-29:
  showModalBottomSheet; the sheet stays up across taps
```

What each sheet does once the lock lands:

```yaml
label sheet:
  the account closed (NoAccount): the write is refused and the sheet
    says so in its own line (label_sheet_actions.dart:122-137). Nothing
    is lost.
  a storage fault (Internal): the write can succeed, on a note the
    editor says it can no longer read.
colour sheet:
  every tap is refused by _changed and nothing is said. The lock's
  snackbar is on the editor's Scaffold, under the modal sheet.
```

This is bounded: nothing is lost that the person could not see, and
back still leaves. But a sheet left open over the lock should not do
anything the editor refuses, and it should not hide why.

`B096` is the same "snackbar under the sheet" problem for the list's
colour sheet. Whichever lands second can reuse the other's place for
the sentence.

## Open question

- **Who closes or guards the sheets.** Either (a) the lock pops every
  route above the editor, as `_closeOnceGone` does, and then says its
  sentence over the editor, where it can be seen. This fixes both
  sheets and the hidden sentence in one place. Or (b) each sheet
  checks: the label sheet's `run` refuses while `_editor.unreadable`,
  and `onChosen` says the lock's sentence when the pick is refused for
  it. (a) is the default unless the maintainer wants a sheet to stay
  up over a locked editor.

# Goal

Once the editor is locked, no sheet opened from it writes to the note,
and the person sees why the editor is locked.

# Acceptance Criteria

- With the label sheet open, a lock that lands leaves no label write
  reaching the core for this note. A widget test drives an `Internal`
  read refusal through the fake core, then taps a label, and fails at
  the base.
- With the colour sheet open, a lock that lands and a tap that follows
  both end with the lock's sentence on screen, above any sheet. Tested,
  and red at the base.
- The `NoAccount` case still says the refusal and loses nothing
  (a test pins it).
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- The label sheet: found in `B133`'s execution and review (2026-09-25).
- The colour sheet: found in `B133`'s review (2026-09-25).
- `mobile/lib/notes/editor/note_editor_screen.dart:251-265, :272-284,
  :431-456, :717-723, :917-930`
- `mobile/lib/notes/editor/open_note_editor.dart:1434-1436,
  :1661-1674`
- `B096`: the list's colour sheet hides a refusal the same way.
