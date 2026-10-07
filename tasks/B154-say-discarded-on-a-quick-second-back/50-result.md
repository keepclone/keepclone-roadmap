# Result: B154

## Commit

```text
fix(editor): still say a new note was discarded after a quick second back

Back twice on an empty new note, the second press inside the first
leave's read: the second popped at once, and the first trashed the note
behind it. Answered after the exit animation, it said nothing; answered
during it, the screen was still mounted, so it said the sentence and
popped the list beneath as well. _leave now takes its messenger and
route before it waits, says the discard over whatever is underneath,
and pops only while its route is current, as _trash does.

Closes B154
```

Steps the lead's brief took over: the branch (cut from b01bcaf4), the
commit (made on the branch with the maintainer's permission passed on
by the lead), and every status change (`roady task start`/`review` not
run; this file and `40-log.md` are uncommitted in the store).

## Summary

One function changed: `_leave` in `note_editor_screen.dart`. It takes
the `ScaffoldMessenger`, the `Navigator` and its `ModalRoute` before it
awaits `leave()`. A discard is said through the messenger whether the
screen is still up or not. The pop happens only while the route is
still current. `leave()`, `_left`, `_readHoldsNothing`, `_asked`,
`_trash` and the snackbar's queueing are untouched.

The plan's "pop only if still mounted" was not enough: a popped route
stays mounted through its exit animation, and a read answering inside
it popped the list too (`40-log.md`). The guard is now
`route.isCurrent`, the check `F148` gave `_trash`.

The sign-out case is shown unreachable by reading, with no code, as the
plan's veto row decided.

## Acceptance Criteria

- **Two backs on a wordless new note, read held: one pop, one trash,
  the sentence shown; fails at the base.** Two tests in
  `note_editor_screen_test.dart`, "an empty one, back pressed twice and
  its read answered once the editor is gone" and "… while the editor
  slides out". Each checks one `didPop`, one `Trash`, one `CloseNote`,
  the host screen and "Empty note discarded". At b01bcaf4 the first
  fails on the sentence (0 found), the second on `didPop` (2, not 1).
- **After B132, a held pick: the refused picture is said, then the
  discard.** `note_pictures_test.dart`, "a new note with no words, back
  pressed twice mid-pick and every picture refused": "3 pictures are
  too large to attach." then "Empty note discarded", one `Trash`, one
  `CloseNote`, the host screen up. At b01bcaf4 it fails on "Empty note
  discarded" (0 found).
- **`CloseNote` sent once.** Asserted in all four new tests; "leaving
  closes the session" and "the second back pops at once, and the pick
  finishes behind it" stay green. (`T082` has not landed.)
- **A leave that never answers still lets the person out.** "a picker
  that never answers holds the session open, and a second back still
  pops" stays green: the second back's `leave()` answers false at once,
  and its route is current, so it pops.
- **The sign-out pop while the Trash is out.** Unreachable, by reading
  at b01bcaf4: `account_screen.dart:215` is the only `popUntil` over
  every route in `mobile/lib`; `AccountScreen` is built only at
  `main.dart:219`, from the list's drawer; the editor pushes only the
  picture viewer (`note_pictures.dart:85`); no `pushAndRemoveUntil`,
  `pushReplacement` or `removeRoute` exists. So the editor is never
  beneath the account screen. Said in `editor.md`'s Delete table.
- **Analyze clean, tests green.** `fvm flutter analyze`: "No issues
  found!". `fvm flutter test`: "+1807: All tests passed!".

A guard test beside them: "one whose words only the core holds, back
pressed twice while its read is out: kept, and nothing said" — no
`Trash`, no snackbar, one `didPop`. At b01bcaf4 it fails on `didPop`
(2).

## Changes

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  _leave takes messenger, navigator and route before it waits; says the
  discard through the messenger; pops only while the route is current
mobile/test/notes/editor/note_editor_screen_test.dart:
  _Note refuses a Note read no session holds (NoteNotOpen), as the core
  and the pictures test's _Note do; _pumpPushed takes a NavigatorObserver
  (_Pops, counting didPop); _pressBackTwice; three new tests
mobile/test/notes/editor/note_pictures_test.dart:
  one new test, the pick case
mobile/doc/architecture/editor.md:
  "A new note's pictures are read before it is closed": the second
  back; "Back waits for the pick": the discard follows the pick's
  sentence; "A note gone from the account": _leave's isCurrent check;
  the Delete table: the sign-out row
```

## Tests

```yaml
fvm dart format .:        one file reformatted (the screen test)
fvm flutter analyze:      No issues found!
fvm flutter test:         +1807: All tests passed!
cairn arch check:         no findings
red at b01bcaf4:          the four new tests named above, each failing
                          as stated (lib change set aside, tests kept)
device:                   none; the plan names no device step
```

## Documentation

`mobile/doc/architecture/editor.md`, four places named above. No ADR:
nothing here outlives the task as a decision. No toolbox row: no new
command.

## Findings

- Fixed in the task: at the base, a second back whose first leave
  answered during the exit animation popped the list as well as the
  editor (the black screen the gone-close section describes). The
  `isCurrent` guard is the fix; the "slides out" and "words only the
  core holds" tests cover it.
