# Plan: Let the test fakes refuse what the real core refuses

## Open to veto

Defaults taken in preparation, under a lead, with the maintainer away.
Each holds unless the maintainer strikes it.

| # | Chosen | Rejected | Why |
| --- | --- | --- | --- |
| 1 | One session rule in `FakeCoreClient`: `Note` refused `NoteNotOpen` unless an `OpenNote` for that id was answered `Done` after the last `CloseNote` or `Start` | A helper each fake opts into; a fix per fake | `mobile/CLAUDE.md` keeps the core's fake in `test/support/` so fakes do not disagree; every fake but three that never answer `Note` is built on it; an opt-in is forgotten by the next fake |
| 2 | The rule covers `Note` only | Also `Edit`, `Undo`, `Redo`, `HoldCaret`, `MarksOn` | The task's finding is the read; the others are refused by several fakes already, and widening turns more files red for no recorded bug. Named under Noticed in the result |
| 3 | A recorded walk (`FakeCoreClient.replaying`) is exempt | Enforce it there too | Its answers are the core's own, recorded by `golden_path.rs` |
| 4 | Per-fake session tracking that agrees with the rule stays; one that disagrees goes (the copy review world's `_open`, which `CloseNote` never clears) | Strip every per-fake `_held` | Several `_held` flags also govern `Edit` and `HoldCaret`; removing them is churn outside the finding |
| 5 | The copy review world keeps answering `CloseNote` with `Done` | Refuse a close of a note no session holds | The core answers `Done` for any close (`application/editor.rs` `close_note`, the engine's `close`); T082 found the same |
| 6 | A `Trash`, `Restore` or `DeleteForever` naming a note the fake does not hold is refused `NoSuchNote` in the four single-note fakes, not only `note_editor_screen_test.dart` | That one file, as first written | Same rule, same arm, three more fakes answer any id; `DeleteForever` of the note outside the trash is `NoteNotInTrash` (`notes.rs`) |
| 7 | `WithholdingCore` answers lane commands in send order, with no mode that answers out of it | Keep free order; or lane order with a named opt-out for tests that show the editor does not lean on the transport | ADR-0038: "Commands are answered in the order they were sent". An opt-out is the fault this task removes. Costs the tests that show a wait the transport already gives (see Risks; reported as a signal) |
| 8 | `Devices`, `RevokeDevice`, `AttachmentBytes` held on their own, beside the order | All commands in one order | `BridgeCoreClient._answeredByItsCall` sends exactly these beside the lane |
| 9 | A failing `FakeCoreClient` answer fails the reply future; `send` never throws | Keep the synchronous throw | `BridgeCoreClient.send` never throws; its reply fails |
| 10 | Every core fake that fails with `StateError` fails with `CoreUnavailable(stopped)` instead; no runtime guard in `FakeCoreClient` | A guard that rejects any other thrown type | A guard's throw is caught by the screens' catch-all and logged, so it would not fail the test; the sites are few and named |
| 11 | `aStatus` derives `queued` (at least the waiting notes) and the flag from `notesWaitingForRoom`, and asserts on a contradiction: `queued` set below that length, the flag set `false` while anything is queued or owed, or waiting notes with `accountState` not `full` | Derive everything, or assert everything | Matches how B138 derived the flag; a contradiction a test spells out is a mistake to stop, not to repair silently (`status.rs` lists waiting notes only for a full account) |
| 12 | `lineSaying('')`, and so `noteSaying` with blank lines, and `aNote(body: '')` build a line with no spans | A new fixture for the core's shape beside the old | The lead asked the fakes to match the core's shape (T047's result); two shapes for one line is the drift this task removes |
| 13 | Three phases, each its own executor and each leaving the gates clean | One executor | Phase C alone touches about twenty files and a hundred holds; see Phases |
| 14 | A test the new rules turn red because the app is wrong is skipped with the filed id as its skip reason, unchanged otherwise | Leave it red; or rewrite it | Red breaks the gate every later phase and task runs; a rewrite hides the finding; a skip naming the id keeps the claim and points at the fix |
| 15 | `depends_on: T061` | Write against 052267e9 | T061 rewrites `fake_core_client.dart`'s default answer and the `_Note` switch in `note_editor_screen_test.dart` that phase A edits. T080 shares files but not regions (`_in` and counts), so no dependency on it |

## Phases

Each phase ends with the mobile gates clean, so the lead can commit
it on its own and run the next with a fresh executor. The order is
A, B, C: A and B both edit `fake_core_client.dart`; C goes last
because it may restate tests A and B touched. A and B may run in one
executor if the lead prefers; C runs alone. If phase C does not fit
one executor, its executor stops at a clean point (see C's last step)
and reports which files are left.

## Analysis

What the core refuses is in `10-description.md`, "What the core
refuses, read in `application/` at 052267e9". Line numbers below are
at 052267e9 and move with T061.

### The read of a note no session holds (phase A)

- `mobile/test/support/fake_core_client.dart` `send` calls the test's
  answer for every command. `Note` is answered whatever was opened or
  closed, unless the test's own fake checks.
- Fakes that check today: `open_note_editor_test.dart` `_Core`
  (~3580), `note_editor_screen_test.dart` `_Note` (~2520),
  `note_pictures_test.dart` (~145), `marks_on_test.dart` (~444),
  `checklist_editor_test.dart` (~523),
  `notes_list_under_sync_test.dart` (~288),
  `note_purged_elsewhere_test.dart` for its own note only (~404).
- Fakes that answer any read: `phase_route_test.dart` (~1032),
  `notes_list_copy_mark_test.dart` (~185), `sync_screen_test.dart`
  (~1234), `note_editor_hashtag_test.dart` (~640),
  `note_editor_hashtag_placement_test.dart` (~433),
  `note_editor_colour_test.dart` (~421),
  `note_editor_trash_selection_test.dart` (~155),
  `note_checklist_body_test.dart` (~2313),
  `note_editor_copy_notice_test.dart` (~184),
  `recorded_checklist_test.dart` (~52, one recorded reply by name, not
  a replay), `notes_list_new_note_test.dart` (~118),
  `notes_list_pictures_test.dart` (~70), `notes_list_back_test.dart`
  (~87), `notes_list_note_back_test.dart` (~166),
  `trash_view_test.dart` (~146), `note_purged_elsewhere_test.dart`
  for other notes (~405).
- `copy_notice_test.dart` `_World` (~1517-1556): `_open` is filled by
  `OpenNote` and never cleared, since `CloseNote` falls to
  `_ => done`. A read after a close is answered.
- `notes_list_screen_test.dart` (~70-131) has no `Note` arm, so a read
  is answered `Done`, the typed call throws `CoreAnsweredOtherwise`,
  and the editor pushed by the plus never opens. Tests at ~754-818
  and ~1090 run the list under an editor that failed to open.
- The app reads only after `openNote` (`lib/notes/editor/
  open_note_editor.dart` 431, 1025; `lib/sync/copy_review_screen.dart`
  180), so the rule should hold for every screen test. A red test is
  either a test that arranged no open, or the app reading after a
  close: the second is a finding.
- Which tests turn red is not known: the guard runs `fvm` only from
  the checkout's `mobile/`, so preparation could not probe.

### A note-naming command for a note the fake does not hold (phase A)

- `note_editor_screen_test.dart` `_Note` (~2524-2535): `Trash`,
  `Restore`, `DeleteForever` answered for any id;
  `DeleteForever` is `Done` even with `trashedAt` null.
- `note_pictures_test.dart` (~162-163), `open_note_editor_test.dart`
  (~3606), `notes_list_new_note_test.dart` (~122): `Trash` or
  `Restore` answered for any id.
- `copy_notice_test.dart` `_World`: `Trash` falls to `_ => done` for a
  note not in `notes`.

### The core's test helper (phase A)

- `core/crates/keepclone-core/tests/application_editor.rs` 208-219,
  `current_view`: "A note no session holds answers 0" reads as the
  core answering 0. The helper folds any refusal into 0.

### Failures the bridge never produces (phase B)

- `FakeCoreClient.send` calls the answer synchronously, so a throwing
  answer throws out of `send`. The bridge never does: its reply future
  fails, with `CoreUnavailable` only.
- `StateError` thrown by a core fake: `copy_notice_test.dart` (~1527,
  `goneOnAcknowledge`), `labels_screen_test.dart` (~38),
  `notes_list_selection_test.dart` (~109), `notes_list_label_test.dart`
  (~122), `notes_list_new_note_test.dart` (~134, ~157),
  `notes_list_drag_test.dart` (~148), `open_notes_view_test.dart`
  (~103; and `_Silent` ~1183-1190), `note_pictures_test.dart`
  `removeThrows` (~112, ~221, the test at ~1413),
  `withholding_core_test.dart` `_Failing` (~91; its test checks the
  failure is forwarded, which holds for `CoreUnavailable` too).
  `label_sheet_actions_test.dart` (~186) fails a `run` that stands for
  a core call; T061 rewrites that file, so check it after T061.
- Not core fakes, out of scope: `account_screen_test.dart` ~548 (the
  secret crossing), `attach_pictures_test.dart` ~131 (the attach
  callback), `log_*`, `theme_mode_store_test.dart`.
- By reading, no test passes only because of `StateError`: the screens
  catch `CoreRefused` by type and everything else in one catch-all,
  which takes `CoreUnavailable` the same way (`start_screen.dart` 65
  is the one place that names `CoreUnavailable`). A red test after
  the switch from a synchronous throw to a failed future is a finding:
  a failure the device would leave unhandled.

### Statuses and notes the core never sends (phase B)

- `mobile/test/sync/status_fixture.dart` `aStatus`: `queued` defaults
  to 0 and the flag ignores `notesWaitingForRoom`;
  `sync_screen_test.dart` ~210-226 builds two waiting notes with
  `queued` 0 and the flag clear. In the core the waiting notes are a
  subset of the queued records, and exist only for a full account
  (`application/status.rs` `notes_waiting_for_room`).
- `mobile/test/notes/editor/note_fixture.dart` `lineSaying` (~131)
  builds one empty span for `''`; `noteSaying` splits on `\n`, so
  every blank line in every fake body has it. `status_fixture.dart`
  `aNote` does the same for `body: ''`. The core answers `spans: []`
  (`fixtures/golden-path/trash.json`, `trashedNote`).

### Answers out of send order (phase C)

- `mobile/test/support/withholding_core.dart` hands each command to
  the inner fake at once and holds only the reply of commands
  `withholds` picks; every other reply is handed over at once. So a
  held read lets later edits answer, which `BridgeCoreClient` never
  does. Used in about twenty files, about a hundred holds:
  `open_note_editor_test`, `note_editor_screen_test`,
  `note_checklist_body_test`, `note_editor_hashtag_test`,
  `marks_on_test`, `checklist_editor_test`, `note_pictures_test`,
  `note_purged_elsewhere_test`, `trash_view_test`,
  `notes_list_selection_test`, `notes_list_drag_test`,
  `notes_list_screen_test`, `notes_list_label_test`,
  `notes_list_new_note_test`, `open_notes_view_test`,
  `labels_screen_test`, `label_sheet_test`, `phase_route_test`,
  `sync_clock_test`, `sync_running_test`, `devices_screen_test`,
  `account_screen_test`, `offer_recovery_kit_test`.
- Test-file cores that hold out of order: `copy_notice_test.dart`
  `_HeldReply` (~1705-1735; its comment claims "a later read finish
  first" can happen over the bridge, false since B130), used by the
  tests at ~648 ("whichever read answers last") and ~686;
  `phase_route_test.dart` `_HeldStart` (~891, `Start` held while
  every other command answers). `note_pictures_test.dart` `_InOrder`
  (~243) already hands on in order.
- Holding `SyncPass` (`sync_clock_test.dart` `_isPass`) stands for a
  pass in flight. The core answers a pass `Accepted` at once and says
  its end with `PassFinished` (`application/record.rs` `sync_pass`),
  so in send order a held pass holds every later command too.
- Tests that hold an edit while a read answers, to show the editor
  waits whatever the transport does: `open_note_editor_test.dart`
  ~689, ~708, ~1637, ~1655 and others holding `Command_Edit`.
  `mobile/doc/architecture/editor.md` ~585-593 describes this
  practice.

## Implementation Strategy

### Phase A

1. In `FakeCoreClient`, keep a set of held note ids. After the test's
   answer: an `OpenNote` answered `Done` adds its id; a `CloseNote`
   removes its id whatever it was answered (the core closes even when
   the seal fails); a `Start` empties the set. Before the test's
   answer: a `Note` whose id is not held is answered
   `Reply.refused(failure: Failure.noteNotOpen(noteId: id))` and the
   test's answer is not called (the core read nothing). Not in replay
   mode. The doc comment says the rule and cites `read_note`.
2. Run the suite. Triage each red test: if the test sent no `OpenNote`
   where the app would, arrange the open; if the app read after a
   close or before an open, it is a finding: file it and skip the
   test with the filed id (veto row 14, Boundaries).
3. `copy_notice_test.dart` `_World`: drop `_open`; `_read` answers the
   note from `notes`, since the shared rule refuses an unheld read
   before it. Add a `Trash` arm: `NoSuchNote` for an id not in
   `notes`, `Done` otherwise. `CloseNote` stays `Done`.
4. The four single-note fakes: a `Trash`, `Restore` or `DeleteForever`
   naming another id is refused `NoSuchNote`; in
   `note_editor_screen_test.dart` a `DeleteForever` of its own note
   with `trashedAt` null is refused `NoteNotInTrash`.
5. `notes_list_screen_test.dart`: add a `Note` arm answering a note.
   Check the tests at ~754-818 and ~1090 still claim what their names
   say with the editor open.
6. `application_editor.rs` `current_view`: the comment says the
   helper answers 0 when the core refuses the read, and that a test
   arranging a refusal of its operation then meets that refusal
   rather than a panic here.
7. Docs: `mobile/doc/architecture/editor.md` ~599-600 says the shared
   fake refuses the read, not "the editor's fakes";
   `mobile/doc/slices/core/core.md` gains a heading stating that the
   shared fake refuses a read of a note no session holds, and why.

### Phase B

1. `FakeCoreClient.send`: an answer that throws becomes a reply
   future failed with what it threw; `send` returns normally. The
   commands list and ids are recorded first, as now.
2. Each listed `StateError` in a core fake becomes the
   `CoreUnavailable(kind: stopped, …)` the file already uses, or one
   declared like `open_note_editor_test.dart` ~3084. `_Silent` fails
   with it too. Test names and comments that say "throws" say what
   the bridge does ("the core stops").
3. `note_pictures_test.dart` `removeThrows` takes `CoreUnavailable`;
   the test at ~1413 says it stands for a stopped core, like
   `attachThrows` beside it.
4. `aStatus`: `queued` becomes nullable, derived as the number of
   waiting notes when unset; the flag derives from the result. Asserts
   per veto row 11. Fix each test the asserts stop.
5. `lineSaying('')` and `aNote(body: '')` build `spans: []`. A red
   test is either a test that read `spans.single` of a blank line
   (fix the test) or the editor failing on the core's shape (a
   finding).

### Phase C

1. `WithholdingCore`: a lane command's reply is handed over only once
   every lane reply sent before it has been handed over, held or not.
   `Devices`, `RevokeDevice` and `AttachmentBytes` are held on their
   own, as now. `letThrough`, `releaseOldest` and `release` keep their
   meaning for the picked replies; a picked reply still waits for
   every earlier lane reply. The class comment drops "a later read
   finishing first" and says the order is ADR-0038's.
2. `withholding_core_test.dart`: claims for the new order (a held
   reply holds the replies sent after it; a reply beside the lane does
   not wait; let-through of a later reply waits for an earlier held
   one).
3. `_HeldReply` and `_HeldStart`: hold later lane replies the same
   way, or are replaced by `WithholdingCore`.
4. Run the suite and work file by file. For each red test: restate
   what it proves in send order (rename it if the name claims an
   order), or remove it and say why in the log. A test holding
   `SyncPass` to stand for a pass in flight answers the pass and
   withholds its `PassFinished` instead, where that is what it is
   about.
5. `editor.md` ~585-593: say how the attach-before-read wait is shown
   now, or that it is not shown by a fake, matching what the tests do.
6. If the work does not fit: land `WithholdingCore`'s order behind a
   constructor flag that defaults to the old behaviour, move files
   over one by one, and stop at a clean point; the last executor
   makes the order the only behaviour and removes the flag. No flag
   remains when the task ends.

## Files to Modify

```yaml
phase A:
  mobile/test/support/fake_core_client.dart: the session rule
  mobile/test/sync/copy_notice_test.dart: _open dropped, Trash arm
  mobile/test/notes/editor/note_editor_screen_test.dart: Trash,
    Restore, DeleteForever of another id; DeleteForever outside trash
  mobile/test/notes/editor/note_pictures_test.dart: the same
  mobile/test/notes/editor/open_note_editor_test.dart: Restore of
    another id
  mobile/test/notes/list/notes_list_new_note_test.dart: Trash of
    another id
  mobile/test/notes/list/notes_list_screen_test.dart: a Note arm
  core/crates/keepclone-core/tests/application_editor.rs: comment
  mobile/doc/architecture/editor.md: the read-after-close sentence
  mobile/doc/slices/core/core.md: the shared fake's rule
  any test file the rule turns red: its arrangement only
phase B:
  mobile/test/support/fake_core_client.dart: failed reply, no throw
  the StateError sites listed in Analysis
  mobile/test/sync/status_fixture.dart: derive and assert
  mobile/test/sync/sync_screen_test.dart: the full-account test, if
    the asserts stop it
  mobile/test/notes/editor/note_fixture.dart: empty line, no spans
phase C:
  mobile/test/support/withholding_core.dart: send order
  mobile/test/core/withholding_core_test.dart: its claims
  mobile/test/sync/copy_notice_test.dart: _HeldReply and its tests
  mobile/test/phase_route_test.dart: _HeldStart
  the test files listed under "Answers out of send order", as red
  mobile/doc/architecture/editor.md: the attach-before-read lines
```

## Task Checklist

- [ ] Check the assumptions in Definition of done against the tree
      T061 left; a broken one is a log line.
- [ ] A1 the session rule in `FakeCoreClient`
- [ ] A2 triage every test it turns red; file what is a finding
- [ ] A3-A5 copy review world, single-note fakes, list screen
- [ ] A6 `current_view` comment; A7 the two docs
- [ ] A gates clean
- [ ] B1 failed reply instead of a throw
- [ ] B2-B3 `StateError` to `CoreUnavailable`
- [ ] B4 `aStatus`; B5 empty lines
- [ ] B gates clean
- [ ] C1-C3 send order in the holding cores
- [ ] C4 restate or remove each test that relied on the old order
- [ ] C5 `editor.md`
- [ ] C gates clean; no transition flag left

What each new or changed test must prove, as claims:

- A note read with no `OpenNote` answered `Done` is refused
  `NoteNotOpen`; so is one after `CloseNote`, and one after `Start`.
- An `OpenNote` that was refused does not let a read through.
- A replayed walk is answered as recorded, whatever was opened.
- The copy review world refuses a `Trash` of a note it does not hold
  and takes a `CloseNote` of any note.
- Each single-note fake refuses a note-naming command for another id.
- A failing answer reaches the caller as a failed reply, and `send`
  returns.
- `aStatus` with waiting notes reports them queued and undelivered;
  a contradiction spelled out by a test stops it.
- A blank line drawn by the editor is the same with no spans as it
  was with one empty span.
- A held lane reply holds every lane reply sent after it; a reply
  beside the lane does not wait; letting a later reply through does
  not hand it over before an earlier held one.

## Boundaries

- **Change no file under `mobile/lib/` or `core/crates/*/src/`.** A
  red test that shows the app or the core wrong is a finding filed
  with `roady`, not a fix here. Data loss, a freeze or a block of a
  v2.1 task goes to `--milestone v2.1`; anything else to
  `--milestone none`.
- **Never bend a test to pass.** A test that turns red because the app
  reads after a close, or leaves a failure unhandled, stays as a
  claim: the executor files the finding and skips the test with the
  filed id as the reason. It is never rewritten to avoid the order
  that shows the bug.
- **Do not make any fake refuse a `CloseNote`**: the core answers
  `Done` for every close, even a second one (T082).
- **Do not touch the list fakes' admission rules** (`_in`, counts,
  windows): T080's.
- **Do not touch T061's `plainly` or its batch answers** in
  `fake_core_client.dart` and the list tests beyond what the session
  rule and the failed reply need.
- **Do not change `golden_path.dart`, the walks under
  `core/crates/keepclone-core/fixtures/golden-path/`, or
  `FakeCoreClient.replaying`'s order check.**
- **Do not edit `mobile/packages/keepclone_core/`** (generated).
- **No transition flag survives the task** (phase C, step 6).
- **No new dependency.**

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

The core lines are for phase A's comment only.

Assumptions about the tree, to check before the first edit:

- T061 has landed: `FakeCoreClient` answers through `plainly`, and the
  editor label sheet sends `ActOnNotes`. The `Trash`, `Restore` and
  `DeleteForever` single commands still exist and the editor still
  sends them.
- Every fake that answers `Note` is built on `FakeCoreClient`, or
  wraps one; `_Silent`, `_HeldStart` and `_Failing` answer no `Note`.
- The app sends `Note` only through `CoreEditor.note`, and only after
  `openNote` (`open_note_editor.dart`, `copy_review_screen.dart`).
- `BridgeCoreClient._answeredByItsCall` names exactly `Devices`,
  `RevokeDevice`, `AttachmentBytes`.
- The document crate gives an empty line no spans (`line.text.spans()`
  in `application/editor.rs` ~998); the one recorded sample is
  `trash.json`.
- No test outside `test/support/` constructs `Status` with
  `notesWaitingForRoom` set but `sync_screen_test.dart` ~218.

## Risks

- **The red count is unknown.** Preparation could not run a probe. If
  phase A or C turns most of the suite red, the cause is more likely
  one wrong rule in the shared fake than a hundred findings; the
  executor checks the rule against `application/` before triaging.
- **Phase C removes a kind of test.** The editor's waits (an attach
  before a read, a mark before a keystroke) were shown by answering
  the later command first. In send order a fake cannot show them, and
  the waits stay in `open_note_editor.dart` unproven by a test. Shown
  by: tests removed with "relied on an order the bridge never
  produces" in the log. Reported to the lead as a signal.
- **Phase C is large.** About twenty files and a hundred holds; most
  holds are of commands nothing is sent behind and will not turn red.
  Shown by: the executor's context running out before C4 ends; step
  C6 is the way out.
- **A failed future where a throw was.** A screen that sends without
  awaiting could leave the failure unhandled, which the test runner
  reports as an error in a test that passed before. That is the device's
  behaviour, so it is a finding, not a reason to keep the throw.
