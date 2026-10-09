# Result: T062

## Commit

Committed as `1b7450d6` on `fix/T062-log-a-bug-opening-the-account-screen`
(from `68bc4230`) by the executor, with the lead's permission (see "Steps the lead took over").

```text
fix(notes): log what was thrown when a screen over the list will not open
```

## Steps the lead took over

```yaml
status changes: the lead ran `roady task start T062`; the executor ran
  no `roady task` command and committed nothing in the store. The lead
  commits 40-log.md and 50-result.md and puts the task up for review.
commit: the executor committed on the task branch, in the project's
  format, no push; no message is proposed here.
escalation: to the lead, in the executor's report.
```

## Summary

Every route over the notes list (the account, settings, the editor's
pushes, the sync surfaces' run) goes through one catch, in
`OpenNotesView.pausedDuring`. That catch now binds what was thrown and
its stack trace and logs them as `SEVERE` under the logger
`OpenNotesView`, with a fixed message. The `bool`, the `finally`, every
caller and every sentence are unchanged.

## Acceptance Criteria

```yaml
- criterion: a route that throws writes one SEVERE record with the
    error and its stack trace, and no note text
  evidence: widget tests 'an account route that throws logs what was
    thrown, once, with no note text' and 'a settings route that throws
    logs what was thrown, and says so' (notes_list_selection_test.dart).
    Each checks the single SEVERE record, `error` identical to the
    thrown object, a stack trace, and (account) a message without the
    note's title 'groceries'.
  can fail: on 68bc4230 with the tests added, both fail with
    "Bad state: No element" at `_severe(records).single`.
  editor and sync run: not tested directly; they reach the same catch
    through `_runCovered` -> `_covered` -> `pausedDuring`. Settings is
    the plan's proof that the log sits on the shared path, not on the
    account's.
- criterion: the sentence is still said once, and the list stays live
  evidence: the same two tests find their sentence once; the existing
    'an account route that throws leaves the view live' still passes
    unchanged in its steps (its drawer scroll moved into a helper).
- criterion: a route left normally logs nothing
  evidence: 'an account or settings route left normally logs nothing'.
  can fail: with a `_logger.severe` added after `await elsewhere()`,
    it fails: "Expected: an empty iterable / Actual: ([SEVERE]
    OpenNotesView: mutation, [SEVERE] OpenNotesView: mutation)".
    Reverted.
- criterion: notes-list.md says the throw is logged
  evidence: "The list pauses while another route is on top" gains
    the sentence; `grep -c "logs what was thrown"` is 0 at 68bc4230,
    1 on the branch.
- criterion: format, analyze, test, arch check clean
  evidence: see Tests.
```

## Changes

```yaml
mobile/lib/notes/list/open_notes_view.dart: a file-level
  `_logger = Logger('OpenNotesView')`; `pausedDuring`'s catch logs the
  error and stack trace as SEVERE; its doc comment says so and why.
mobile/test/notes/list/notes_list_selection_test.dart: `_pumpOver`
  takes `onSettings`; helpers `_openFromTheDrawerFoot`, `_recordLogs`
  (cancelled in a tear-down), `_severe`; three new widget tests.
mobile/doc/architecture/notes-list.md: one sentence on the log.
```

## Tests

```yaml
fvm dart format .: 0 files changed
fvm flutter analyze: No issues found
fvm flutter test: All tests passed (+1951)
cairn arch check: No findings
device: none (the plan has no device step)
```

## Documentation

`mobile/doc/architecture/notes-list.md` updated. No sentence the person
sees was reworded (`T063`).

## Follow-up

None filed.

# Noticed
- The "logs nothing" test filters SEVERE only; a WARNING or INFO on the normal path would still pass (reviewer, nit).
- notes-list.md line 75 names "every push and the account route" and not settings; settings is a push, so it stays true (reviewer, nit).
