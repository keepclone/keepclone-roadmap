# T117 result

## Commit

Committed on `test/T117-one-fake-holds-a-cores-answer` (the lead's
brief gave permission), one commit over `42c76bb0`:

```text
test(mobile): hold a core's answer in tests through one shared fake

Twenty-one decorators in twenty test files each held a core's answer
until the test let it go; five were the same class, copied, so a fix
to how holding works reached one file. WithholdingCore in test/support
now holds the answers a test picks, and mobile/CLAUDE.md names it
beside the shared fake. copy_notice_test keeps _HeldReply, which holds
one command once.

Closes T117
```

Steps the lead's brief took over from the skill:

- status changes: the lead ran `roady task start T117` and runs
  `roady task review`; this run ran no `roady task` command and
  committed nothing in the store
- the commit: made on the task branch, not proposed
- escalation: goes to the lead, in the executor's report

## Summary

`mobile/test/support/withholding_core.dart` adds `WithholdingCore`: a
`CoreClient` over any other that sends each command on at once and
holds the answer when its settable `withholds` predicate picks the
command. `letThrough([which])`, `releaseOldest()` and `release()` hand
answers over; `holding` counts them. 21 of the 22 decorators in the
inventory are replaced by it. Test titles, assertions and expected
values are unchanged; only the arrangement changed: which class is
built, and which call lets an answer through.

Where to look:

- `withholding_core.dart`, the new file
- open_note_editor_test: a three-line extension keeps
  `core.client.commands` readable through the hold
- account and devices tests: `_pump` keeps its `mintAfter` future and
  releases the hold when that future completes
- sync_clock_test: six tests set and release the hold on the client
  instead of a `holdingPass` completer

## Acceptance Criteria

```yaml
- criterion: >-
    One fake in mobile/test/support/ holds the answers to the commands
    a test picks until the test lets them go; the decorators in the
    inventory that it expresses use it, and any left is named with why
  evidence:
    - test/support/withholding_core.dart is the one fake;
      `grep -rn "implements CoreClient" mobile/test` finds 6 classes
      (26 on the base). The others are FakeCoreClient, _HeldReply,
      and three that are not in the inventory
    - "left in its file: _HeldReply (sync/copy_notice_test.dart). It
      holds the first send of one command and not a second equal one.
      A predicate holds every equal send, so the tests would be
      arranged differently, not just renamed."
    - "not in the inventory, and not a hold of an answer: _InOrder
      (note_pictures_test) delays the send itself, the bridge's order;
      _HeldStart (phase_route_test) is a whole fake; _Silent
      (open_notes_view_test) never answers"
  showed: met

- criterion: No test changes what it asserts
  evidence:
    - "every changed line under mobile/test, in `git diff 42c76bb0
      HEAD`, grepped for check( expect( .equals deepEquals isTrue
      isFalse isEmpty isNull findsOne findsNothing findsWidgets
      because: testWidgets( test( group( : no hit. Any assertion or
      title touched would hit"
    - "check( and expect( counted per changed file, base against
      branch: equal in every changed file"
    - "`fvm flutter test --reporter json` on 42c76bb0 and on the
      branch: the same 1960 tests by file and name, every one success
      on both (`diff` of the two sorted lists is empty)"
  showed: met

- criterion: mobile/CLAUDE.md's testing rule names it beside the shared fake
  evidence: >-
    Testing, "Fakes go in the test file": the exception is now the
    core's seam in test/support/: fake_core_client.dart, the harness,
    and withholding_core.dart, with what it holds. The base names only
    the fake and the harness
  showed: met

- criterion: cd mobile && fvm flutter analyze and fvm flutter test are clean
  evidence: >-
    analyze: "No issues found!"; test: "+1960: All tests passed!", on
    the commit
  showed: met
```

## Changes

```yaml
mobile/test/support/withholding_core.dart: new; the shared holding fake
mobile/test/notes/list/:
  notes_list_drag_test, trash_view_test, notes_list_label_test,
  notes_list_selection_test: the copied _Withholding replaced
  notes_list_new_note_test: _Holding<T> replaced
  notes_list_screen_test: _SettingsHeld replaced
  open_notes_view_test: _Holding replaced, with the comment arguing
    for a decorator per file
mobile/test/notes/labels/:
  labels_screen_test: _Withholding replaced
  label_sheet_test: _MatchingHeld replaced; a `_matching(query)`
    helper picks one query's answer
mobile/test/notes/editor/:
  note_purged_elsewhere_test: _Withholding replaced
  open_note_editor_test: _Holding replaced; an extension reads the
    fake's commands through the hold
  checklist_editor_test: _Holding replaced
  note_checklist_body_test, note_editor_screen_test: _Gate replaced;
    note_editor_screen_test's hunks are the _Gate sites, the helper's
    parameter type and one unused import, clear of the delete-forever
    taps T063 edits
  note_editor_hashtag_test: _CreateHeld and _MatchingHeld replaced
  note_pictures_test: _InOrder's comment says why it is not the
    shared fake (it named the removed _Holding)
mobile/test/sync/:
  sync_running_test: _Holding replaced
  sync_clock_test: _HoldingPass replaced, with its comment
  copy_notice_test: untouched
mobile/test/auth/:
  account_screen_test, devices_screen_test: _MintAfter replaced
  offer_recovery_kit_test: _HeldSettings replaced
mobile/CLAUDE.md: the exception in the testing rule
mobile/doc/slices/core/core.md, mobile/doc/architecture.md: the
  test/support/ rows and the core slice's paragraph name the fake
```

## Tests

```yaml
cd mobile && fvm dart format .:      226 files, 0 changed
cd mobile && fvm flutter analyze:    No issues found!
cd mobile && fvm flutter test:       +1960: All tests passed! (1960 on the base too)
cairn arch check (repository root):  no findings
by hand or on a device:              none; test-only change
```

## Documentation

Updated: `mobile/CLAUDE.md` (the testing rule),
`mobile/doc/slices/core/core.md` and `mobile/doc/architecture.md`
(what `test/support/` holds). Left alone: `FakeCoreClient`'s doc
comment, which still calls it the one shared fake. It is a Boundary
file, and the sentence still holds: `WithholdingCore` decorates that
fake and does not answer on its own.

## Follow-up

None.
