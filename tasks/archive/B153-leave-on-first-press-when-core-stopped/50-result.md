# Result: B153

## Commit

```text
fix(editor): leave on the first press, and say so, when the core stopped

A way out's command that met a core that did not answer threw out of
the editor: back stayed and said nothing until a second press, and
Delete forever and Restore did the same, so a delete that did nothing
looked like one that worked. A way out now answers taken, refused or
not answered, throws nothing and does not lock; the screen leaves and
says over the screen beneath what was not done.

Closes B153
```

One commit, a5c10637 (rebased by the lead onto main 22ac5e0a as eeff67e3), on `fix/B153-leave-on-first-press-when-core-stopped`,
rebased onto main's 80e25787 (B114, B175, B154, D021), by the lead's
permission (the lead took over the commit, the status changes and
`roady task review`; this session ran no roady command). The rebase's
conflicts and their merge are in `40-log.md`, "Review round 1".

## Summary

Every command a way out sends — `CloseNote`, a new note's discard, the
trash, the delete — goes through `_asked`, which caught refusals only.
It now answers `WayOutAnswer.taken`, `.refused` or `.notAnswered`,
logs a failure that is not a refusal once at severe, and throws
nothing; a way out does not lock. `trashIt`, `deleteForever` and
`restore` answer that value. The screen pops on every answer and,
for Delete, Delete forever and the more sheet's Restore, says over the
screen beneath that the act was not done. Delete whose window read
gets no answer stays and says the core sentence; a refused read keeps
"The trash could not be read. Try again." Look first at `_asked` and
`restore` in `open_note_editor.dart`, then `_leave`, `_trash` and
`_confirmDeleteForever` in `note_editor_screen.dart`.

## Acceptance Criteria

- **One back leaves, says nothing, nothing escapes.** Screen test "back
  leaves at once, says nothing, and sends CloseNote once" (every
  command stopped after the draw): editor gone, no `SnackBar`, one
  `CloseNote`. At bed70a1f it fails: `CoreUnavailable` thrown out of
  `_leave` through `PopScope`, and `NoteEditorScreen` still found.
- **Delete forever and Restore leave on the first tap and say so.**
  "Delete forever leaves on the first tap…" and "the more sheet's
  Restore leaves…, not the lock's sentence": editor gone, the "not
  deleted" / "not restored" sentence on the screen beneath, the lock's
  sentence absent. Both fail at base (thrown, editor still up).
  Editor tests: `deleteForever()` and `restore()` answer `notAnswered`;
  a `restore()` on an editor already locked by trouble answers
  `notAnswered` and sends no `Restore`; one the core took answers
  `taken` though the read after it met a stopped core.
- **A `Trash` with no answer leaves, says so, no Undo.** "Delete whose
  Trash gets no answer leaves…": one `Trash` sent, editor gone, "not
  moved to the trash" shown, no notice, no Undo. Fails at base (no
  `Trash` sent: the `CloseNote` threw first).
- **Window read with no answer stays, no "Try again"; refused keeps
  the old sentence.** "Delete whose window read gets no answer
  stays…": editor up, no question, the core sentence, no "Try again",
  no `Trash`, one severe record from the screen's logger. Fails at
  base ("The trash could not be read. Try again." shown). The existing "a window that cannot be read asks
  nothing…" (a refused read) still passes with the old sentence.
- **A wordless new note's back leaves without "Empty note
  discarded".** Screen test "back on a wordless new note leaves…",
  fails at base. Editor test: a drawn wordless new note whose core
  stops at `CloseNote` sends `Note, CloseNote, Trash` and `leave()`
  answers false; one whose core stops before the read is logged once
  at severe, read and close together ("…logged once at severe, its
  read and its close together"; two records before the review fix).
- **A gone note whose `CloseNote` meets a stopped core raises no
  uncaught error.** `note_purged_elsewhere_test.dart`, "a note gone
  whose CloseNote meets a core that has stopped…": editor gone, "This
  note was deleted forever." shown, one `CloseNote`, no exception. At
  base: `CoreUnavailable` uncaught from `_closeOnceGone`'s `leave()`.
- **`_allButClose` is gone.** `git grep allButClose` finds nothing;
  its eight uses stop every command (`_everyCommand`) and pass. Before
  the change, five of them fail at base, from the teardown's `leave()`.
- **editor.md says what a way out does.** New heading "A way out leaves
  on its first use, and throws nothing, when the core does not answer"
  (`cairn context` prints it for both bound files) with a `trap:`
  block on `open_note_editor.dart` and `note_editor_screen.dart`; the
  lock's table row; the Delete section's two tables; the session-close
  section. `cairn arch check`: no findings.
- **Analyze clean, tests green.** See Tests.

## Changes

- `mobile/lib/notes/editor/open_note_editor.dart` — `WayOutAnswer`;
  `_asked` answers it, logs once at severe (not where the lock logged
  one), throws nothing; a new note's read before its discard logs
  through the same once-flag; `leave()` answers true only for a taken
  discard; `trashIt`, `deleteForever`, `restore` answer `WayOutAnswer`.
- `mobile/lib/notes/editor/note_editor_screen.dart` — `_leave` (with
  B154's messenger, navigator and route taken first) says "not
  restored" after the pop; `_trash` splits the window read's refusal
  from no answer, logs no answer at severe (`Logger('NoteEditorScreen')`)
  and says "not moved to the trash" after a `Trash` with no answer;
  `_confirmDeleteForever`
  takes the messenger first and says "not deleted" after the pop.
- `mobile/lib/notes/editor/widgets/say_why_disabled.dart` — the three
  sentences, beside `sayItWasDeletedForever`, taking a messenger.
- `mobile/test/notes/editor/open_note_editor_test.dart` — the group "a
  way out the core does not answer throws nothing and locks nothing"
  (11 tests); `_allButClose` replaced by `_everyCommand`; `_stopsAt`;
  the severe-log test now checks after leaving.
- `mobile/test/notes/editor/note_editor_screen_test.dart` — the group
  "a way out the core does not answer leaves on its first use" (6
  tests); `_allButClose` replaced by `_everyCommand`.
- `mobile/test/notes/editor/note_purged_elsewhere_test.dart` — the
  gone close's test; `_World.stopsAtTheClose`.
- `mobile/doc/architecture/editor.md` — as above.

## Tests

On the rebased tree, from `mobile/`: `fvm dart format .` (one line of
the new log call rewrapped, then clean), `fvm flutter analyze` (No
issues found), `fvm flutter test` ("+1844: All tests passed!"). From
the root: `cairn arch check` (no findings); `cairn context` on
`open_note_editor.dart` and `note_editor_screen.dart` prints the
trap's new heading.

## Device check

None run, none owed by the plan: a core that stops cannot be brought
about on a phone on demand. The widget tests drive the real screen
over a fake that throws `CoreUnavailable(stopped)` where the reply
would be, as the bridge's typed calls do.

## Documentation

`mobile/doc/architecture/editor.md` only. Left alone: the gone
section's "Every other way out stops short of its own pop" (still
true), and the lock section's "back is the way out".

## Follow-up

- Noticed, not this task's (button acts are outside its Boundaries): a
  trashed note locked by trouble answers a tap with "Notes in Trash
  cannot be edited." and a Restore whose `restore()` is not sent and
  says nothing.
- From the plan's Risks, still as it was: a More-sheet Restore on a
  trashed note locked by a refusal (not trouble) is not sent and
  leaves silently.
