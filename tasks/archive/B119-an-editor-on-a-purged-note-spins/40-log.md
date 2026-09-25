# Log — B119

Branch `fix/B119-an-editor-on-a-purged-note-spins`, cut from `main` at
`f39b230` (the plan was written against `0cddf6b`).

## Baseline at f39b230, before the first edit

```yaml
fvm flutter analyze: "No issues found!"
fvm flutter test: "+1481: All tests passed!"
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test: 78 suites ok, 1172 passed, 0 failed, 43 ignored
cairn arch check: exit 0, "10 findings (unused)" — all notices, none new
git diff --stat f39b230 -- core: empty
grep import sync/ in lib/notes/editor: nothing
grep Failure_NoSuchNote in open_note_editor.dart: nothing
grep "deleted forever" in say_why_disabled.dart: nothing
```

## Seams moved since the plan (0cddf6b -> f39b230)

```yaml
open_note_editor.dart (plan line -> f39b230 line):
  open():               212-230 -> 228-245
  leave():              239-250 -> 259-276, rewritten by B120: a new note
                        with no words sets _closed, waits for pictures in
                        flight, reads, then _closeSession; _sessionClosed
                        is its own flag (312-328)
  _reconcileWhenReady:  530-535 -> 592-597
  _reconcileNow:        537-586 -> 599-647
  _raised:              782-793 -> 844-855
  _afterRefusal:        804-816 -> 866-878
  refresh():            1265-1283 -> 1327-1346
note_editor_screen.dart:
  _leave:               188-201 -> 189-203
  _followTheTrash:      215-229 -> 212-228
fakes: open_note_editor_test.dart's _Core already refuses Note with
  NoteNotOpen while no session holds the note (B120); the new purge mode
  builds on that rather than beside it.
```

The gone path goes through B120's `leave()` ahead of its read: `_gone`
joins the `!justCreated || !_holdsNoWords` test, so a gone note sends
`_closeSession()`'s one `CloseNote` and nothing else — no read, no
`Trash`, no discard.

## The plan's premise, corrected by the core test

The plan (SD variant "nothing typed", Analysis, AC 7) says a read after
the purging pass answers `NoSuchNote`. **It answers `NoteNotOpen`.** The
core test, first written to the plan's sentence, failed:

```text
thread 'an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused'
panicked at crates/keepclone-core/tests/application_rows.rs:362:5:
assertion `left == right` failed
  left: Refused { failure: NoteNotOpen { note_id: "37309f3e-..." } }
 right: Refused { failure: NoSuchNote { note_id: "37309f3e-..." } }
```

`read_note` refuses a note no session holds before it looks for the
note (`Command::Note`'s doc: "a note no session holds is
NoteNotOpen"), and the pass dropped the session. So the sequence the
shell meets is: `NoteChanged(Remote)` -> `Note` refused `NoteNotOpen`
-> `notOpen` reconcile -> `OpenNote` refused `NoSuchNote`. `Edit`
answers `NoteNotOpen`, as the plan said; `CloseNote` answers `Done`.
The test pins that sequence. Nothing in the fix changes: the gone arm
keys on `NoSuchNote` naming this note, which arrives from `OpenNote`
(and from `open()`'s first `OpenNote`, and from any write the core
refuses that way). The editor tests' `purge()` fake and the screen
tests' world answer the same way; the doc section states it.

## Red, seen before green

The editor's arm and the screen's close were written before the tests,
so the base file does not compile against the tests (the getters are
new). Red was shown by the plan's mutations on the new code instead,
each restored byte-for-byte from a scratch copy afterwards (`diff`
against it: same).

```yaml
arm_disabled (NoSuchNote falls back to refused), open_note_editor_test:
  - "a pass that purged it is asked about once, and then only closed
     [E] Expected: <19> Actual: <0>"   # the bound spent, test ended
  - "a keystroke queued behind the pass ... [E] Expected: <19> Actual: <0>"
  - "a first read refused for good ends at once [E] Expected: <19>
     Actual: <0>"
  - "a repaint that finds it gone ends the same way [E] Expected: <19>
     Actual: <0>"
  - "a note this screen made that is gone is closed, not discarded [E]
     Which: at [<2>] is 'Note'"
  - "a caret move refused behind the pass is not something lost [E]
     Expected: true Actual: <false>"   # gone
noteId_match_dropped:
  - "NoSuchNote naming another note leaves this one open [E]
     Expected: false Actual: <true>"
first_read_bypasses_the_arm (open() wants `refused` instead):
  - "a first read refused for good ends at once [E] Expected: <19>
     Actual: <18>"
caret_move_counted_as_an_act:
  - "a caret move refused behind the pass is not something lost [E]
     Expected: false Actual: <true>"
leave_without_the_gone_test (B120's read runs for a gone new note):
  - "a note this screen made that is gone is closed, not discarded [E]
     Expected: ['Note', 'OpenNote', 'CloseNote']
     Actual: ('Note', 'OpenNote', 'Note', 'CloseNote')"
screen_close_removed, note_purged_elsewhere_test:
  - "a pass that purged the open note closes the editor onto the list
     ... [E] Expected: no matching candidates Actual: Found 1 widget
     with type \"NoteEditorScreen\""
  - the same for "a note nothing was owed on", "a character refused
    behind the pass", "a note gone before its first read"; the sheet
    test: "Found 1 widget with text \"Label note\""
screen_single_pop:
  - "a sheet open over the editor closes with it ... [E] Expected: no
     matching candidates Actual: Found 1 widget with type
     \"NoteEditorScreen\""
clause_always:
  - "nothing typed, nothing said about it [E] Expected: no matching
     candidates Actual: Found 1 widget with text \"This note was deleted
     forever. What you typed ...\"" (and four "Found 0 widgets with text
     \"This note was deleted forever.\"")
clause_never:
  - "a character refused behind the pass adds the second clause [E]
     Expected: exactly one matching candidate Actual: Found 0 widgets
     with text \"This note was deleted forever. What you ...\""
```

Every regression of the arm fails on the fakes' bound (20 `NoSuchNote`
answers, then the note answers a read with a reply no read can have,
which ends the loop as trouble) — the suite ends in under a second
either way.

Two of the plan's mutations do not bite as it expected, because of how
the close is built, and are recorded rather than forced:

```yaml
"send nothing on the gone path — the CloseNote count is 0":
  the screen's dispose calls leave() too, so dropping the gone path's
  own leave() still sends the one CloseNote when the route is disposed.
  The count stays 1; the one exit holds either way.
"let leave() report the discard — the sentence appears":
  the gone path does not read leave()'s answer, so no discard sentence
  can come from it. What can regress is leave() reading and trashing a
  gone new note, and that mutation fails as quoted above.
```

## Where the screen tests live

All the screen-level tests of the plan's checklist 4 — (b), the sheet,
(c) both ways, the new note — are in one new file,
`mobile/test/notes/editor/note_purged_elsewhere_test.dart`, over one
world with `SyncRunning` and `SyncBanners` under the pushed editor,
rather than split with `note_editor_screen_test.dart`. They share the
fake that purges, and `_Note` there has no session model to purge.

## Event order the tests use (plan risk `fake_ordering`)

`NoteChanged(Remote)` then `NoticeRaised(DeletedElsewhere)`, raised
together with the notice list already answering the copy — the order
`application.rs` raises them in a pass. For (c) the keystroke is sent
after the purge with its answer held, the pass's events raised, then
the answer released: the order the bridge delivers them.

## Round 2 (review of 301bbea)

### Double pop (HIGH, the reviewer's)

`_leave`, `_trash` and `_confirmDeleteForever` await the core and then
pop if `mounted`. The route stays mounted through its exit animation,
so when the reopen's `NoSuchNote` lands while one of them awaits a
`CloseNote` queued behind it, `_closeOnceGone` pops the editor and the
awaited pop then pops the list. Two tests in
`note_purged_elsewhere_test.dart` hold `OpenNote` and `CloseNote` and
answer them oldest first, a frame apart. `_Withholding` now holds by a
predicate and releases oldest first. Red before the fix:

```text
back pressed while the reopen is out leaves the list standing [E]
  Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "write a note": []>
a trash confirmed while the reopen is out leaves the list standing [E]
  Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "write a note": []>
```

(The trash test first failed on a missing `TrashWindow` answer in the
world's fake, which put up "The trash could not be read" in place of
the question. The fake now answers 30 days. The red above comes after
that.) Fix: `if (!mounted || _closingGone) return;` in `_leave`, and
`mounted && !_closingGone` before the pops in `_trash` and
`_confirmDeleteForever`; both tests green. Restore reaches the pop
through `_leave(restoring: true)`, so the same guard covers it. Delete
forever has no race test of its own (the reviewer asked for back and
trash). The nit: `_trash` returns `if (!mounted || _editor.gone)` after
`trashWindow()`.

### Low tests, both pinned

```text
_refusedAnAct = false removed from _show:
  an edit refused and then drawn over is not something lost [E]
    Expected: false  Actual: <true>
the refresh() guard removed:
  a repaint or a read for the more sheet asks nothing once gone [E]
    Expected: <5>  Actual: <6>
the readAgain() guard removed: the same test, Expected: <5> Actual: <6>
```

The refresh and readAgain guards are pinned by a test, not described
as holding by construction: nothing but the guard stops them sending a
read.

### Docs and store

- `core/doc/architecture/application-api.md`: a purged open note now
  answers `NoteNotOpen` to a read or an edit, and `NoSuchNote` to the
  reopen, as the core test pins. The gate line "git diff --stat
  f39b230 -- core: only tests/application_rows.rs" now shows this doc
  too, by the lead's instruction.
- `mobile/doc/architecture/editor.md`: a paragraph saying why the other
  ways out check the closing flag before they pop.
- 10-description.md: the Abstract's sequence and AC 7 corrected to "Note
  and Edit answer NoteNotOpen, OpenNote answers NoSuchNote" (the lead's
  ruling). The status was not touched.

### Gate, round 2

```yaml
cd mobile && fvm dart format .: "Formatted 215 files (0 changed)"
cd mobile && fvm flutter analyze: "No issues found!"
cd mobile && fvm flutter test: "+1499: All tests passed!"
cd core && cargo fmt --check: exit 0
cd core && cargo clippy --all-targets -- -D warnings: "Finished", no warning
cd core && cargo test: exit 0; 78 suites, 1173 passed, 0 failed, 43 ignored
cairn arch check: "10 findings (unused)", the baseline's notices
git diff --stat f39b230 -- core: tests/application_rows.rs (58),
  doc/architecture/application-api.md (7)
git diff --stat f39b230 -- core src, keepclone-sync, bindings,
  mobile/packages, frontend: empty
grep import sync/ in lib/notes/editor: nothing
grep Failure_NoSuchNote: open_note_editor.dart:912
grep "deleted forever": say_why_disabled.dart:91-92
```

## Round 3

- The reviewer's re-check found the guard at `_confirmDeleteForever`
  (`note_editor_screen.dart:763`) right and needed but pinned by no
  committed test. Added "a delete forever confirmed while the reopen
  is out leaves the list standing" to the "a way out already under
  way" group in `note_purged_elsewhere_test.dart`; the world's fake
  gained `trashedAt`.
- Red with `&& !_closingGone` removed:
  `Expected: exactly one matching candidate` /
  `Actual: _TextWidgetFinder:<Found 0 widgets with text "write a note": []>`
- Gate: `fvm dart format .` "Formatted 215 files (0 changed)";
  `fvm flutter analyze` "No issues found!";
  `fvm flutter test test/notes/editor/` "+452: All tests passed!".
- Amended into the single commit, tip `b29e8dd`.
