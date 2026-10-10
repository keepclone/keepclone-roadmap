# Result — T083

All three phases are done (plan, "Phases"), on branch
`test/T083-test-fakes-refuse-what-the-core-refuses`, tip 2dbd33b5,
rebased onto main 061fb618 with no conflict. Review round 1 is folded
into the phase C commit.

## Commits

```yaml
fb23bc61: "test(core): let the shared fake refuse a read no session
  holds (phase A)"
571d976d: "test(core): let the fakes fail and answer only as the core
  does (phase B)"
2dbd33b5: "test(core): let the held fakes answer in the order commands
  were sent (phase C)"; footer "Closes T083"; holds review round 1
```

The executor made all three commits on the task branch, with
permission passed on by the lead. Only phase C carries a `Closes`
footer. The phase A and B messages say which phase each is.

Review round 1's fixes were folded into the phase C commit. That
commit also holds two changes outside phase C's subject:

- **The session on `CreateNote`.** `FakeCoreClient` now holds a
  session over the note a `CreateNote` makes, as the core does.
- **The comment in `open_note_editor.dart`.** It is the one change
  under `mobile/lib/`, comment only; the lead allowed it past the
  Boundaries.

## Under a lead

The lead's brief took over these steps of `task-execute`:
`roady task start` and `roady task review` (not run), the store
commits (the lead makes them), and the commit in the worked
repository (made on the task branch, one per phase).

## Summary

- **The read of a note no session holds (A).** `FakeCoreClient`
  keeps the set of notes a session holds. An `OpenNote` answered
  `Done` adds the note, and so does a `CreateNote` answered with the
  new note's id, as the core holds a session over the note it makes
  (`account/notes.rs` `create_note`). A `CloseNote` removes it, however
  it was
  answered. A `Start` empties the set. A `Note` read of a note not in
  the set is refused `NoteNotOpen` before the test's answer is asked.
  A replayed walk is not checked.
- **Note-naming commands (A).** The four single-note fakes refuse a
  `Trash`, `Restore` or `DeleteForever` naming another note with
  `NoSuchNote`. The editor-screen fake also refuses `DeleteForever` of
  its own note outside the trash with `NoteNotInTrash`. The copy
  review's world drops its own open set and refuses a `Trash` of a note
  it does not hold. `CloseNote` is `Done` everywhere. The list screen's
  fake answers `Note`, so the editor the plus pushes opens.
- **Failures (B).** `FakeCoreClient.send` returns normally when the
  answer throws, and the reply fails instead. A replayed walk's order
  check is the one throw left, because it is the test failing. Every
  core fake that stood for a stopped core with `StateError` now uses
  `CoreUnavailable(stopped)`.
- **Statuses and notes (B).** `aStatus` derives `queued` from the
  waiting notes, and the flag from the result. It asserts on three
  contradictions: waiting notes on an account that is not full,
  `queued` below their number, or the flag set `false` while anything
  is queued or owed. A blank line from `lineSaying` and an empty
  `aNote` body have no spans.
- **Order (C).** `WithholdingCore` hands answers over in the order the
  commands were sent. A held answer holds every later one, and letting
  a later one through waits for the earlier one. `Devices`,
  `RevokeDevice` and `AttachmentBytes` wait for the answers sent before
  them, and nothing waits for theirs, as in `BridgeCoreClient`. The
  copy review's `_HeldReply`, the phase route's `_HeldStart` and the
  pictures test's `_InOrder` follow the same order, and none hides a
  failed reply nobody awaits. 14 tests are restated in send order. 2
  that pinned an order the bridge never produces are removed.
  `40-log.md` ("Phase C" and "Review round 1") gives each one and why.
- **The core helper (A).** `current_view`'s comment says the helper,
  not the core, answers 0 after a refusal.

## What the new rules turned red

| run | result | meaning |
| --- | --- | --- |
| A: session rule alone | +2244, 0 red | every app read follows an `openNote` |
| A: all of phase A | +2261, 0 red | |
| B1: failed reply, not a throw | +2261, 0 red | no screen leaves a failed command unhandled where a test makes one fail |
| B2-B3: `CoreUnavailable` for `StateError` | +2262, 0 red | screens catch both in one catch-all |
| B4: `aStatus` derived and asserted | +2262, 0 red | the full-account test runs under a real status; no test spells out a contradiction |
| B5: blank lines with no spans | +2262, 0 red | the editor draws both shapes the same |
| C1: send order alone | +2258, 14 red | each red pinned an order the bridge never produces; none was an app bug |
| C: before review | +2268, 0 red | 12 restated, 4 removed, 4 claims of the new order added |
| after the rebase on 52a4a96a | +2270, 0 red | B226's tests added |
| review round 1 | +2273, 0 red | 2 of the 4 removed tests rewritten for send order; the `CreateNote` session test |
| after the rebase on 061fb618 | +2281, 0 red | the tests main gained (B049, B127, B177) |

The phase A rule-alone run caveat: the copy-notice edits were saved
while that run was going. They only move the same rule into the shared
fake.

Among the 14 reds, one also showed a fake lie. The hashtag test's fake
took an `AddLabel` on a trashed note, where the core refuses it
`NoteInTrash`. In send order the editor sends that `AddLabel`, because
the create answers before the read that would show the trash. The fake
now refuses it, and the app handles the refusal: the token stays, the
field is read-only, and the trash sentence shows.

The phase A rule catches the bug it was written for. The editor was
changed by hand for one run (not committed) to send `CloseNote` before
its leave-time read. `notes_list_new_note_test.dart`, whose fake has no
session check of its own, then turns two tests red with the rule on
(`+17 -2`) and none with it off (`+19`).

## Acceptance Criteria

- **Every fake built on `FakeCoreClient` refuses `Note` with
  `NoteNotOpen` unless an `OpenNote` for that note was answered `Done`
  after the last `CloseNote` or `Start`; a replayed walk is exempt.**
  - `test/core/fake_core_client_test.dart` covers: a read with no open,
    after a close, after a `Start`, after a refused open, for another
    note, and without asking the test's answer. It also covers the read
    between open and close, a close of an unheld note (`Done`), and a
    replayed read with no open before it.
  - With the rule turned off by hand, the six refusal tests and the copy
    world's "a read after its CloseNote" fail (`+81 -7`,
    `T083-rule-probe.txt`).
  - The mutant run above shows the rule reaching a fake that never
    checked.
- **`notes_list_screen_test.dart`'s fake answers `Note` with a note.**
  The plus test now also expects the editor's `Title` field. Without
  the `Note` arm (the base) it fails (`+44 -1`, `T083-list-probe.txt`).
- **`copy_notice_test.dart`'s world refuses a `Trash` of a note it
  does not hold and answers `CloseNote` `Done` for any note.** The
  group "the world answers as the core does" has three tests. On the
  base, `Trash` fell to `_ => done`, so the first would fail there.
- **The single-note fakes and `notes_list_new_note_test.dart` refuse
  `Trash`, `Restore` or `DeleteForever` naming a note they do not
  hold; `note_editor_screen_test.dart` also `NoteNotInTrash`.** Each
  file has a test sending the three for `note-2`, and the editor-screen
  file has one more for `NoteNotInTrash`. On the base, each command was
  answered `Done` (or `_trashing`, `_restored`).
- **`current_view`'s comment says the helper answers 0 on a refusal,
  and why.** `core/crates/keepclone-core/tests/application_editor.rs`
  208-214.
- **`WithholdingCore` and every test-file core that holds replies
  answers in send order; `Devices`, `RevokeDevice`, `AttachmentBytes`
  go beside it as over the bridge; each test that relied on the old
  order is restated or removed with the reason logged.**
  - `withholding_core_test.dart` has four new claims: a held answer
    holds the later ones; letting a later answer through waits for the
    earlier held one; an answer beside the order waits for the answers
    sent before it; nothing waits for an answer beside the order. The
    first three fail on the base, which handed unheld answers over at
    once. The fourth also passes there; it guards against making the
    three wait for later answers.
  - `_HeldReply` is built on `WithholdingCore`. `_HeldStart` chains
    each answer on the one before, through a completer, so a failed
    reply stays unhandled where nobody awaits it.
    `note_pictures_test.dart`'s `_InOrder` already handed commands on
    in order. It now sends `AttachmentBytes` beside that order, and
    chains through a completer too.
  - The 14 reds and what became of each are in `40-log.md`, "Phase C"
    and "Review round 1". 12 were restated at first. Of the 4 removed,
    2 are rewritten for send order in round 1:
    - "a burst whose read lands on a locked editor…": the keystroke's
      own `HoldCaret` fails while the read is out.
    - "a read in flight when a button act locks the editor…": the
      read is sent behind a held `SetPinned`.
  - Each rewritten test fails when its guard is removed by hand
    (`unreadable ||` in `_burstSentAgain`; `|| _writeRefusal != null`
    in `_reconcileNow`). 2 removals stand. One can never happen in send
    order; the reviewer found the other covered by the test near line
    2843. The final suite is green.
  - Not as the plan wrote it: the plan said "a reply beside the lane
    does not wait". The bridge makes those three wait for the answers
    sent before them, and the fake copies the bridge (lead's call,
    logged).
- **No fake fails a reply with anything but `CoreUnavailable`; a
  failing `FakeCoreClient` answer fails the reply; "a delete that
  throws" stands for `CoreUnavailable`.**
  - "an answer that fails reaches the caller as a failed reply, and
    send returns" fails on the base, where `send` threw.
  - A grep for `StateError(` in `test/` finds no core fake. What is
    left: two test guards ("the sheet sends label actions only") and
    fakes that are not core fakes. Those are routes, pickers, attach
    callbacks, the log, the keystore, the secret crossing in two files,
    `largest_font_sideways_test.dart`'s text-finding helpers and
    `core_client_test.dart`'s bindings.
  - The test is now "a delete that meets a stopped core is logged as
    severe, with what the bridge failed it with". `removeThrows` takes
    only a `CoreUnavailable`.
- **`aStatus` cannot build waiting notes with `queued` below their
  number or the flag clear; the full-account test runs under a status
  the core answers.** `test/sync/status_fixture_test.dart` covers the
  derived values, a larger `queued` kept, and four contradictions
  throwing `AssertionError`. On the base, `queued` was 0 and nothing
  asserted.
- **An empty line built by the test fixtures has no spans.**
  `status_fixture_test.dart` has "an empty body is a line with no
  spans". `lineSaying('')` has no test file of its own; the B5 run
  staying green under the new shape is what shows it.
- **A test that turns red is a finding filed, not a test bent to
  pass.** Phases A and B turned nothing red. Phase C's 14 reds each
  pinned an order the bridge never produces; none was an app bug, so
  nothing was filed. Each restated test keeps its claim, and the
  arrangement now reaches it in send order. One claim had to change:
  the hashtag test now checks the core took no label, not that no
  `AddLabel` was sent, because in send order the editor cannot know
  the note was trashed before it sends one. Two tests that could not
  be reached in send order were removed, with the reasons logged.
- **The mobile and core gates are clean.** See Tests.

## Changes

```yaml
phase A:
  mobile/test/support/fake_core_client.dart: the session rule
  mobile/test/core/fake_core_client_test.dart: new; the rule's claims
  mobile/test/sync/copy_notice_test.dart: _open dropped, Trash arm,
    three tests of the world
  mobile/test/notes/editor/note_editor_screen_test.dart,
  note_pictures_test.dart, open_note_editor_test.dart,
  mobile/test/notes/list/notes_list_new_note_test.dart: other-note
    refusals, NoteNotInTrash, a test each
  mobile/test/notes/list/notes_list_screen_test.dart: a Note arm; the
    plus test checks the editor drew the note
  core/crates/keepclone-core/tests/application_editor.rs: comment only
  mobile/doc/architecture/editor.md: the shared fake refuses the read
  mobile/doc/slices/core/core.md: heading and trap block for the rule
phase B:
  mobile/test/support/fake_core_client.dart: a throwing answer fails
    the reply
  mobile/test/sync/status_fixture.dart: queued derived, asserts; empty
    aNote body has no spans
  mobile/test/sync/status_fixture_test.dart: new
  mobile/test/notes/editor/note_fixture.dart: lineSaying('') no spans
  ten StateError sites, _Silent and _Failing: CoreUnavailable(stopped)
  mobile/doc/slices/core/core.md: "The shared fake fails a reply the
    way the bridge does"
phase C:
  mobile/test/support/withholding_core.dart: send order; the three
    commands beside it wait for earlier answers
  mobile/test/core/withholding_core_test.dart: four claims of the order
  mobile/test/sync/copy_notice_test.dart: _HeldReply over
    WithholdingCore; two tests close with Back; one renamed
  mobile/test/phase_route_test.dart: _HeldStart in order, through a
    completer; two tests wait out frames
  mobile/test/notes/editor/note_pictures_test.dart: _InOrder sends
    AttachmentBytes beside its order, through a completer
  mobile/test/support/fake_core_client.dart: a session on CreateNote
  mobile/test/core/fake_core_client_test.dart: the CreateNote test
  mobile/doc/slices/core/core.md: the session sentence names CreateNote
  mobile/lib/notes/editor/open_note_editor.dart: comment only, on
    _readHoldsNothing (lead's call, past the Boundaries)
  mobile/test/notes/list/trash_view_test.dart: _choose/_pump settle
    flag; four tests
  mobile/test/notes/editor/note_purged_elsewhere_test.dart: two tests
    open the question before the pass
  mobile/test/notes/editor/note_editor_hashtag_test.dart: AddLabel on
    a trashed note refused NoteInTrash; one test
  mobile/test/notes/editor/open_note_editor_test.dart: three restated
    (two of them rewritten in review round 1), two removed
  mobile/doc/architecture/editor.md: the attach-before-read wait rests
    on the send order and is named unproven
```

## Tests

```yaml
fvm dart format .:      0 files changed, at 2dbd33b5
fvm flutter analyze:    No issues found, at 2dbd33b5
fvm flutter test:       +2281, All tests passed, at 2dbd33b5
                        (T083-rb2-test.txt)
cargo fmt --check:      clean (phase A's core comment change)
cargo clippy --all-targets -- -D warnings: clean, exit 0 (phase A)
cargo test:             not run; the one core change is a comment
cairn arch check:       No findings (phase A)
```

## Documentation

- `mobile/doc/slices/core/core.md`: "The shared fake refuses a read of
  a note no session holds" (with a trap block; it names `OpenNote` and
  `CreateNote` as what opens a session) and "The shared fake fails a
  reply the way the bridge does".
- `mobile/lib/notes/editor/open_note_editor.dart`: the comment on
  `_readHoldsNothing` rests the decision on the send order and names
  the editor's own wait as unproven by tests.
- `mobile/doc/architecture/editor.md`: the read-after-close sentence
  names the shared fake. The attach-before-read sentence now rests on
  the send order (ADR-0038) and says no test shows the editor's own
  wait.

## Noticed

- Plan row 2 keeps the shared rule to `Note`. `Edit`, `Undo`, `Redo`,
  `HoldCaret` and `MarksOn` of an unheld note are answered as each
  fake says.
- The per-file session flags (`_held` and others) still repeat the
  shared rule for `Note`. They stay by plan row 4.
- `sync_clock_test.dart` holds `SyncPass` to stand for the clock's own
  command still being out. It is kept, since that can happen over the
  bridge.

## Follow-up

None filed.
