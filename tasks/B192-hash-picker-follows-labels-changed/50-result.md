# Result — B192

## Commit

Committed on the task branch under the lead's permission (the brief
took the commit over):

```text
branch: fix/B192-open-picker-shows-labels-changed-elsewhere
base:   488d77c4
tip:    94579037d976656af5af54c2e1a61bbc536fcd26
```

```text
fix(editor): let an open # picker follow labels changed elsewhere

The # picker asked the core only when the token under the caret
changed, so a label renamed, trashed or made on another device or on
the labels screen kept its old row until the next keystroke. The
editor screen now hears LabelsChanged and asks again about the token
under the caret, through the keystroke's path and its rule that an
older answer never draws over a newer one. With no token under the
caret it asks nothing and forgets the token asked.

Closes B192
```

## Summary

`NoteEditorScreen` subscribes to `core.events` and, on
`CoreEvent_LabelsChanged`, calls the existing `_reaskForTheToken`
(V1, V2). Every other event is ignored. The subscription is cancelled
in `dispose` before the focus nodes go. Nothing else in the picker
changed: `_askAbout`'s ordering, `_create`'s and `_openLabels`'
re-asks (V4), the refusal and the lock are the keystroke path's. Look
at `note_editor_screen.dart` (`_heard`, `_labelsMoved`, `initState`,
`dispose`) and the new group in `note_editor_hashtag_test.dart`.

## Acceptance Criteria

Each new test was run at 488d77c4 (the new test file over the old
screen) and with the fix; each mutation was run on the fix, over the
one test file, and reverted. The outputs quoted are those runs'.

| Criterion | Evidence | At 488d77c4 | With the fix | Mutation run, and what it showed |
| --- | --- | --- | --- | --- |
| 1. A `#token` in the body or a checklist item redraws on `LabelsChanged`: rename, rename out of match, trash, new label | five tests: "a label renamed elsewhere shows its new name with no keystroke", "…renamed to a name the token no longer matches leaves the rows", "a label trashed elsewhere leaves the rows", "a label made elsewhere that matches the token joins the rows", "…under a token in a checklist item" | all five fail, e.g. `Expected: ['Create "wo"', 'Workout']` / `Actual: ['Create "wo"', 'Work']` | pass | the base is the mutation (no subscription) |
| 2. Rows drawn after the event are never replaced by a late answer to an ask made before it | "an answer to an ask made before the labels changed is never drawn once they have": both asks held, the older let through first | fails: `Expected: ['Create "wo"']` / `Actual: ['Create "wo"', 'Work']` | pass | `_askAbout`'s `ask != _asks` replaced by `ask < 0`: this test fails with the same output; no other test in the file fails |
| 3a. No `#token` under the caret: the event asks nothing | "with no token under the caret the core is asked nothing" | passes (the base hears no event) | pass | handler asks `_underCaret?.hashtag.token ?? _askedFor`: fails, `Expected: an empty iterable` / `Actual: ['wo']` |
| 3b. The next `#token` is asked afresh, even the one asked before | "a token asked before the labels changed is asked afresh when it is under the caret again" | fails: `Expected: ['wo']` / `Actual: []` | pass | handler asks the token under the caret but keeps `_askedFor` (V2's other choice): fails, `Expected: ['wo']` / `Actual: []` |
| 4. After the editor closed: asks nothing, throws nothing | "a change after the editor has closed asks nothing and throws nothing: nothing of the editor listens any more" | passes (the base never listens) | pass | `_events.cancel()` removed from `dispose`: fails on `hasListeners`, `Expected: false` / `Actual: <true>`. Without that check the test passed under this mutation (40-log.md) |
| 5. `editor.md` says when the picker asks, `LabelsChanged` included | the yaml block under "The `#` picker decides no name's sameness" has a `re-asked:` line naming `LabelsChanged` | a grep for `LabelsChanged` in `mobile/doc/architecture/editor.md` finds nothing | finds the `re-asked:` line | reading |

## Changes

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  the subscription to core.events (initState), its cancel (dispose,
  before the focus nodes), _heard and _labelsMoved; the doc comments
  of _bodyChanged and _reaskForTheToken name the event as a reason
  to ask
mobile/test/notes/editor/note_editor_hashtag_test.dart:
  nine tests in "when the labels change while the picker is open";
  _Account.onFile is replaceable, through labelsChangedElsewhere,
  which raises LabelsChanged as a pass would
mobile/test/support/fake_core_client.dart:
  hasListeners, so a test sees a subscription that outlived its
  screen (not in the plan's Files to Modify; 40-log.md says why)
mobile/doc/architecture/editor.md:
  the picker's yaml block: re-asked on each LabelsChanged
```

## Tests

```yaml
fvm dart format .:     0 changed
fvm flutter analyze:   No issues found
fvm flutter test:      2372 passed, 0 failed (at 94579037)
  base 488d77c4:       2363 passed, 0 failed
picker test file:      33 passed with the fix (24 before, 9 new);
                       7 of the 9 new fail at 488d77c4
by hand / on a device: none; the plan names no device check
```

## Documentation

`mobile/doc/architecture/editor.md`, the `#` picker's section: when
the picker asks, `LabelsChanged` included. No trap was written: the
one surprise (a test that cannot see a leaked subscription) is about
the test, and the fake's new getter documents it.

## Steps the lead's brief took over

- Status: no roady status command was run; the task was `in-progress`
  when execution started, and the lead moves it on.
- Commit: the code is committed on the task branch, and this file and
  40-log.md are committed in the store, under the lead's permission.

## Follow-up

Noticed:

- The two B084 ordering tests in `note_editor_hashtag_test.dart` pass
  with the `ask != _asks` check removed: over an in-order core the
  older answer lands first and the newer draws over it, so neither
  checks the rows between the two answers.

Tip after the rebase onto 4975b90d: 90cdd41f (the same change; suites rerun green by the lead).
