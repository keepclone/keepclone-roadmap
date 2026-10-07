# B097 result

## Commit

```text
fix(notes): let a long press in the trash open nothing

A trashed card had no long-press recognizer, so its tap won on
release however long the press, and a long press opened the note
where Keep selects it. The trash now claims the long press and does
nothing with it, until it has a selection of its own (B083).

Closes B097
```

Committed as `86281367` on `fix/B097-long-press-in-trash-opens-the-note`,
with the maintainer's permission passed on by the lead. Steps the lead
took over: the status changes (`roady task start`, `roady task review`)
and the commit.

## Summary

`_TrashMasonryState` hands each trashed `NoteCard` an
`onLongPressStart` that does nothing. That builds the card's one
long-press recognizer, which wins the gesture arena at
`kLongPressTimeout` and rejects the tap; a short tap still opens the
read-only editor. `note_card.dart` is unchanged.

## Acceptance Criteria

- **A long press opens no editor and sends no command.** New widget
  test "a long press held still and released opens nothing and sends
  nothing" (`trash_view_test.dart`, group `one card`): no
  `NoteEditorScreen`, the Trash app bar still up, no command after the
  press. On the base it failed: `Expected: no matching candidates /
  Actual: Found 1 widget with type "NoteEditorScreen"`. Passes with the
  change.
- **A tap still opens the read-only editor.** "a tap opens the note
  locked, and leaving it sends no operation for it" passes unchanged,
  as does "a note opened while the run is out keeps the list quiet",
  which taps a card to open it.
- **`notes-list.md` says what a long press in the trash does.**
  `mobile/doc/architecture/notes-list.md`, section "Dragging a card":
  the line that said the trash's cards are drawn without a long press
  (false in effect) now says a long press does nothing, and why it is
  claimed.
- **Red first; checks clean.** Red as above. `fvm dart format .`:
  0 changed. `fvm flutter analyze`: No issues found. `fvm flutter
  test`: see Tests. `cairn arch check`: no findings.

## Changes

```yaml
mobile/lib/notes/list/trash_view.dart: >-
  _claimedForNothing, a static no-op handed to each trashed card's
  onLongPressStart, with the reason in its comment
mobile/test/notes/list/trash_view_test.dart: >-
  the long-press test above
mobile/doc/architecture/notes-list.md: >-
  the trash sentence in "Dragging a card"
```

## Tests

```yaml
fvm dart format .:    Formatted 221 files (0 changed)
fvm flutter analyze:  No issues found!
fvm flutter test:     +1845, All tests passed!
cairn arch check:     no findings
```

No device step; the plan names none (the gesture arena is the same in
a widget test).

## Documentation

`notes-list.md` corrected as above. No other doc mentions a long press
in the trash.

## Follow-up

- The claimed long press gives a trashed card a long-press action in
  the accessibility tree that does nothing (the plan's Risk). No
  semantics test shows it; it goes when `B083` gives the trash a
  selection.
