# Log: B153

## Execution, 2026-10-07 (under the v2.1 lead)

Branch `fix/B153-leave-on-first-press-when-core-stopped`, cut from
bed70a1f (main's tip: B141, B139, B159 and B174 landed).

### The plan's assumptions, checked against bed70a1f

- `B141` landed: held. `leave()` ends in
  `return _asked(() => _core.trash(noteId));` and answers whether the
  core took the trash.
- `_asked` is the only place a way out's command is awaited, and
  nothing else in `leave()` throws: held. `_readHoldsNothing` catches
  `Object`; `_picksAnswered` waits on picks documented never to fail
  and on `_picture`'s completer, completed in a `finally`.
- `_allButClose` is used only at the lines `10-description.md` names:
  broken in its count and lines, not in kind. The screen test used it
  five times (525, 542, 556, 568, 600, not four) and the editor test
  three (2293, 2520, 2537); the lines moved with B141, B159 and B174.
  All eight now stop every command and pass.
- No other screen calls `trashIt`, `deleteForever` or `restore`: held.
  `restore()` has a second caller in the same screen, `_restoreHere`
  (a snackbar's Restore, in place), which ignores the new answer.
- The context's line numbers (`_leave` 218-234, `_trash` 849-879,
  `_confirmDeleteForever` 930-953) moved; the code they describe is
  as described. `_trash`'s window read caught `on Object` in one arm.

### Decisions

- The plan's five veto rows are the lead's decision (read 2026-10-07);
  taken as written.
- `restore()` answers what the core made of the `Restore` itself, not
  of the read after it: the call it hands `_changed` sets a flag once
  the `Restore` answered. Reading `trouble` alone would say "not
  restored" over a note the core restored when only the read after it
  met the stopped core. `_changed` is unchanged (Boundaries).
- The way out's log is skipped where the lock already logged trouble.
  "Logged once" then holds across the lock and the way out; the
  existing test "the lock is logged once at severe" now checks after
  leaving, which it could not before.
- The gone close's test is in `note_purged_elsewhere_test.dart`, not
  in the screen test: its `_World` refuses a purged note as the core
  does (`NoteNotOpen`, then `NoSuchNote` for the reopen), and the
  screen test's `_Note` has no reopen refusal. One flag added there,
  `stopsAtTheClose`.
- "Restore on a note the core had already stopped under" is tested in
  the editor test, not the screen test: after a lock More is greyed,
  so no screen path reaches the sheet's Restore then.

### Red at base

The three lib files were put back to bed70a1f over a temporary commit
and the two screen test files run against them: 13 failures, the six
new screen claims, the gone close, and the five tests that used
`_allButClose` (each now stops `CloseNote` too, which threw out of the
teardown's `leave()`); the thirteenth, "a character the core would not
store", is the window-read test's teardown `leave()` throwing after it
ended. The editor test does not compile at base (`WayOutAnswer` is
new), so its claims have no base run; the screen tests drive the same
paths.

Lead, review round 1: exit back, 2 findings (one path logs twice where the trap says once: back on a wordless new note with the core stopped; the trap heading says a way out never waits on a core that does not answer while the text says it pops once it has answered), no RFC; the reviewer ran five mutations. Noticed: a window read that gets no answer is not logged. Rebase onto main needs one conflict resolved in open_note_editor.dart (trashIt and deleteForever signatures with B175 pick-wait sentence).

## Review round 1

- **Finding 1, a wordless new note's leave logged twice.** Fixed in
  the code, not the doc: `_readHoldsNothing` now logs through
  `_wayOutInTrouble`, so the read's failure sets the once-flag and
  the `CloseNote` after it adds nothing. New editor test "a drawn
  wordless new note left on a stopped core is logged once at severe,
  its read and its close together". Run before the fix it failed:
  "Expected: a List<LogRecord> that has length: <1> / Actual: … <2>".
  The trap says so in one more clause.
- **Finding 2, the heading contradicted the text.** Now "A way out
  leaves on its first use, and throws nothing, when the core does not
  answer"; `cairn context` on both bound files prints it.
- **Noticed, the window read with no answer was not logged.** Folded
  in: the screen has a `Logger('NoteEditorScreen')` and logs it at
  severe; the window-read screen test checks one record. Three lines,
  not one: the import, the logger, the call. editor.md's row says so.
- **Rebase onto 80e25787.** Two files conflicted, not one.
  `open_note_editor.dart`: `trashIt` and `deleteForever` — kept the
  `WayOutAnswer` signatures and "Throws nothing", kept B175's
  pick-wait sentence, dropped "A core that does not answer throws";
  `_leaving` auto-merged with B175's wait before `_closeSession` and
  `_asked`. `note_editor_screen.dart`: `_leave` — kept B154's
  messenger, navigator and route taken first and its pop only while
  the route is current, with my `restored` answer and the "not
  restored" sentence after that pop; the two doc comments joined.
  editor.md and the screen test merged without conflict.

Lead, review round 2: exit accept, 0 findings, no RFC; the reviewer checked the merged code and re-ran the suite. Rebased by the lead onto main 22ac5e0a (clean, docs only since 80e25787): tip eeff67e3; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1844 passed, arch check clean.
