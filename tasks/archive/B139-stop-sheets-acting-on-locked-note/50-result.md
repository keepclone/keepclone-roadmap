# Result: B139

## Commit

Committed on `fix/B139-stop-sheets-acting-on-locked-note` under the
lead's permission:

```text
fix(editor): close the sheets open over a note when it locks

A label or colour sheet left open when the editor locked stayed up.
The label sheet still wrote labels over the screen's client, and the
colour sheet dropped every tap in silence while it covered the lock's
sentence. The lock now pops every popup above the editor, top first,
then says its sentence. It stops at the first page, so the picture
viewer stays.

Closes B139
```

## Summary

`_followTheLock` in `note_editor_screen.dart` now calls
`_closePopupsOverTheLock` before it says the sentence. That pops the
routes above the editor's while the top one is a `PopupRoute`, and only
while the editor's route is active and not current. Sheets, menus and
questions close as dismissed; the picture viewer, a page, stays. The
guard in `_changed` stays for a tap in flight.

Where to look: `_closePopupsOverTheLock` (one `popUntil`), and the
predicate `top == route || top is! PopupRoute<Object?>`.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| Label sheet closes; no label write after the lock; red at base | "the label sheet open when the lock lands closes, and no label is written after it". At base: red, "Label note" found; with the write check first, red on `[Command.addLabel(noteId: note-1, labelId: l-home)]`. Green now. |
| Colour sheet closes; sentence on screen with nothing over it; red at base | "the colour sheet open when the lock lands closes, and the sentence is said where it can be seen". Checks the sentence with `hitTestable()`, the sheet gone with `skipOffstage: false`, no `SetColour`. At base: red on the palette still found, and, reordered, on the sentence not hit-testable. Green now. |
| NoAccount closes the sheet the same way, says the signed-out sentence | "a sheet open when the account closes closes the same way, and the signed-out sentence is said". The fake refuses every command but reads and `CloseNote` with `NoAccount`. Red at base, green now. |
| Picture viewer stays up | `note_pictures_test.dart`: "a lock that lands while the viewer is up leaves it up, with its Delete gone". Red under a mutant that pops to the editor ("Found 0 widgets with type AttachmentViewer"). Also: "a lock that lands while the viewer's Delete asks closes the question and leaves the viewer up", red under both a pop-all and a pop-nothing mutant. |
| editor.md says what the lock does to what is open | The lock's section has a new paragraph: "The lock closes every popup open over the editor before it says its sentence." It names what closes, what stays and why. |
| analyze clean, test green | `fvm flutter analyze`: "No issues found!". `fvm flutter test`: "+1793: All tests passed!". |

Also: "a lock with nothing open over the editor closes nothing" (the
plan's fifth claim). The editor stays and the host screen is still
there. Green at base as well: it guards against a pop too many.

## Changes

- `mobile/lib/notes/editor/note_editor_screen.dart`: `_followTheLock`
  calls the new `_closePopupsOverTheLock` before the sentence. Its doc
  comment says so.
- `mobile/lib/notes/editor/open_note_editor.dart`: the comment on
  `_changed` says what its lock guard is still for. The guard is
  unchanged.
- `mobile/test/notes/editor/note_editor_screen_test.dart`: the colour
  test at `:296` makes the new claim. Three new tests. `_Note` gains
  `closeTheAccount`. New helpers `_tapIfStillUp` and `_labelWrites`,
  and the constant `_signedOut`.
- `mobile/test/notes/editor/note_pictures_test.dart`: `_Note` gains
  `refusesReads`. Two viewer tests.
- `mobile/doc/architecture/editor.md`: the lock paragraph, as above.

## Tests

```yaml
fvm dart format .:      1 file formatted (the screen test), then clean
fvm flutter analyze:    No issues found!
fvm flutter test:       +1793, All tests passed!
cairn arch check:       no findings
```

## Device check

None. The plan names no device step: the lock cannot be brought about
on a phone on demand, and the widget tests drive the real screen.

## Documentation

`mobile/doc/architecture/editor.md`: the lock's paragraph rewritten.
The following "Before the first draw" lines are left word for word,
for B153's rebase. The label-sheet section at the top of the page says
nothing about the lock and is left alone.

## Steps the lead took over

The status changes (`roady task start`, `roady task review`) and the
store commit are the lead's. The commit in this repository was made
under the permission the lead passed on.

## Follow-up

None filed. The plan's Risks still hold: a label sheet that opens in
the moment between its own read and the lock stays up. A popup that
is not the editor's, above it, would be closed too; there is none
today.

Landed on main as 327f6ab2 (the branch tip 27864934, rebased by the lead onto b8f1968a).
