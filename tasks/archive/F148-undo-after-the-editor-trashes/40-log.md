# Log: F148

## Baseline, at 66398c69

```yaml
branch: feat/F148-undo-after-the-editor-trashes, cut at 66398c69 (main)
dart format --set-exit-if-changed: clean
flutter analyze: No issues found
flutter test: 1608 passed, 0 failed
  (the full run reported +1533 -1: the one failure was
  note_editor_screen_test.dart failing to load, because the new tests
  were being written into it while the suite ran. The base version of
  that file, run on its own from `git show 66398c69:...`, is +75, all
  green; 1533 + 75 = 1608)
grep "Note moved to trash" mobile/lib/notes/editor/note_editor_screen.dart: nothing
grep -rn "Note moved to trash" mobile/lib/notes/list/: nothing
grep TRASH_NOTICE mobile/tool/golden_path_check.py: nothing
```

Red at the base (the new tests on today's code): 7 of the 8 new tests,
every one that claims the notice — it shows, Undo sends one Restore
after the Trash, Undo on a note deleted forever, Undo refused
otherwise, Undo with no answer, it replaces a snackbar already up, it
goes by itself. Green at the base, as they claim an absence: a Trash
the core refuses shows no notice, and the four B106 tests that gained
"no notice" (Cancel, a tap outside, a window that cannot be read, a
note trashed elsewhere while it asks). Run: +76 -7.

## Decisions

The lead confirmed the plan's defaults 1-7 before execution, open to
the maintainer's veto at accept: the question stays and the notice
follows it; the editor says it through the messenger taken before the
first await, after its own pop; only after a Trash the core took; Undo
sends Restore with the plan's answers table; dismissal by the list's
rules with persist: false; the golden path's delete step checks the
notice, presses Undo, sees the note back, deletes again; tests on the
editor harness with the fake refusing Restore and Trash for a note
deleted forever.

- `trashIt` answers whether the core took the Trash by having `_asked`
  answer it (true/false) and `_leaving` pass it on. `_asked`'s other
  callers (`_closeSession`, the trash at line 387) await it and drop
  the answer, so their shapes are unchanged; `deleteForever` keeps
  `Future<void>`. Executor's call, inside the plan's "trashIt answers".
- The notice and its Undo are two static methods on the state
  (`_sayMovedToTrash`, `_undoTheTrash`), static so they cannot reach
  the disposed state; the plan said "one private function", and the
  undo's outcome table is a second one to keep each short.
- The fake gained `refusesTrash` and `refusesRestore` (Failure?) and a
  `deletedForever()` that sets both to NoSuchNote; the Trash refusal
  test uses the fault refusal, the "Undo refused otherwise" test sets
  `refusesRestore` to it, the no-answer test uses the existing `stops`.
- The "goes by itself" test first sees the notice, so it is red at the
  base rather than passing on an absence.

## Deviations

- Golden path: the notice's wait polls with `interval=0.0` (dumps back
  to back). A run at host load ~12 trashed the note the second time
  but no dump caught the notice within its ~4 s: the plan's first
  Risk, met. The Undo is tapped from the tree that saw the notice, as
  the plan said.
- Golden path, enrol: a tap-until-the-keyboard-is-up retry was tried
  in `_set_server_url` and taken out again. The swallowed taps were the
  host's load (below), not the script, and the enrol step is not this
  task's.

## Dead ends on the device

Six runs failed before anything F148 touches (enrol or edit): typing
that doubled a key ("hhttp://"), a field that never focused, and an
ANR over "the core did not start:
CoreRefused(Failure.secureStoreUnavailable(message: the keystore did
not answer))". The host's load average was 12-18 at the time (other
executors' builds); the emulator starved. Waiting for load < 6 and
rerunning passed. Not a defect of the change; see Findings in the
result.

## Tip

94c484e2 on feat/F148-undo-after-the-editor-trashes (one commit on
66398c69). mobile: 1616 passed (base 1608, +8 new).

## Round 2 (review of 94c484e2)

Rebased onto 77dfd0f6 (B171) with no conflicts. The fix is amended
into the one commit, and the message is reworded to the rule as
fixed; the tip is 2f34edc0.

- Defect, from the reviewer: back pressed while the Trash is out
  popped two routes. `_leaving` sets `_left`, so `leave()` answers at
  once and `_leave` pops the editor; when the Trash answered, `_trash`
  still saw `mounted`, because the route stays mounted through its
  exit, and popped the host as well. The notice then landed on an
  empty navigator. This predates F148. Fixed the way the reviewer
  said: `_trash` takes the navigator and `ModalRoute.of(context)` with
  the messenger before its first await, pops only while
  `route.isCurrent`, and says the notice whenever the Trash was taken
  and no gone close started, whoever popped.
- New test, "back pressed while the Trash is out closes the editor
  once, and the notice still shows over the screen beneath": `_Gate`
  learned `holdsTrash`, and `_pumpPushed` takes an optional core. It
  was red on 94c484e2 ("write a note": found 0, the host was popped)
  and is green now.
- `_trash`'s doc comment and editor.md (the outcome table, and the
  gone-close paragraph's list of who reads the flag) now state the
  rule as fixed.
- A consequence of the reviewer's rule: the plan's Risk "a sign-out
  pops every route while the Trash is out: no notice lands on the
  connect screen" no longer holds. A taken Trash is now followed by
  the notice whoever popped, sign-out included. It is recorded under
  Findings in the result.
- Gate at 2f34edc0: format clean, analyze clean, 1624 passed, arch
  check no error, the three greps as before. The golden path was not
  re-run (the lead said it need not be).

Review round 2 (2f34edc0): accept; the held-Trash back-press probe gives editor 0, host 1, notice 1; finding 6 judged unreachable in practice (a finding, not a defect).
