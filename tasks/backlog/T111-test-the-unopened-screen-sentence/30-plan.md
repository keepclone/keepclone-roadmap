# Plan: T111

## Open to veto

| # | Default | Why | The other choice |
| --- | --- | --- | --- |
| 1 | The test makes the screen fail by hosting the list under a hand-written navigator whose `push` throws (a `Navigator` subclass whose state overrides `push`), in the test file. | It is the call the list makes (`Navigator.of(context).push`), so the failure goes through the real boundary, and nothing in `lib/` changes. | A `NavigatorObserver` that throws in `didPush`: it leaves the real navigator locked, so the next frame asserts. Or a seam in `lib/` to inject the push: this is a test-only task. |
| 2 | The failing route is a card's tap. | The sentence is one line in `_runCovered`, shared by every caller; a card's tap needs no sync harness. | Also the sync indicator's push, in `notes_list_under_sync_test.dart`, to show the sync surfaces say the same words. |
| 3 | The tests go in `notes_list_selection_test.dart`, group `the destinations`, beside T062's account and settings tests. | Its `_Keep`, `_recordLogs` and `_severe` already serve the same three claims for the account. | A new file under `mobile/test/notes/list/`, with its own copy of the core fake and log helpers. |
| 4 | "Said once" means one snack bar on screen, holding exactly that sentence. A second identical `_say` is not looked for. | `_say` removes the current snack bar before it shows the next, so a repeated identical sentence replaces itself unseen and costs the person nothing. | Count every snack bar shown over the test, which needs a hook into `ScaffoldMessenger`. |
| 5 | The executor adds one trap to `mobile/doc/architecture/notes-list.md`: "A screen whose build throws does not make its push throw", bound to `notes_list_screen.dart`. Only if the executor saw it hold. | The task's first draft assumed the opposite; the next person writing such a test would too. | No doc change; the fact stays in this task only. |

No question here carries a signal: no user is affected, no ADR or
principle is touched, no product direction is chosen.

## Analysis

```yaml
the sentence:
  mobile/lib/notes/list/notes_list_screen.dart:343-346 _runCovered:
    returned = await _covered(route); if false,
    _say('That screen could not be opened. Try again.')
callers of _runCovered:
  332-336 _pushAndDrainOnReturn: () => Navigator.of(context).push(...)
    used by _tapped (446), _writeANewNote (404), _theLabels (372),
    _openReturned (266)
  898, 909, 1018: handed to _ListAppBar, TrashAppBar, SyncBanners;
    the sync surfaces resolve Navigator.of(context) before the run and
    call navigator.push inside it
_covered: 355-365, counts _covering and runs _view.pausedDuring
pausedDuring: mobile/lib/notes/list/open_notes_view.dart:292-303
  pause(); await elsewhere(); on Object catch: logs SEVERE
  'a route over the list could not open' with error and stack trace,
  answers false; finally resume()
_say: 531-538, removeCurrentSnackBar then showSnackBar, persist false
what throws in practice: only push itself (a bug). A pushed screen
  whose build throws does not: push adds the route and returns
  route.popped, and the page is built in a later frame
closest test: notes_list_selection_test.dart 1242-1313 (T062):
  'an account route that throws leaves the view live',
  '... logs what was thrown, once, with no note text',
  'a settings route that throws logs what was thrown, and says so',
  '... left normally logs nothing'; all through injected onAccount /
  onSettings, never through _runCovered
helpers there: _Keep (core fake on test/support's FakeCoreClient,
  changedElsewhere), _pumpOver (MaterialApp(home: list)), _recordLogs,
  _severe
```

## Implementation Strategy

Host the list under a navigator that refuses every push, tap a card,
and assert three claims. The fake is the smallest class that answers
the list's one call: a `Navigator` whose state's `push` throws a
known error. Pop and the drawer are untouched, so the list works
around it. The core stays `_Keep`'s.

Claims each test must prove:

1. A card's tap that cannot open its screen shows "That screen could
   not be opened. Try again." in one snack bar, and no other snack bar.
2. After that failure, a note added elsewhere is drawn: the view was
   resumed.
3. The failure is logged once as `SEVERE`, with the error the fake
   threw and a stack trace, and no note text in the message.

Each claim fails when what it guards is taken out of `lib/`; the
executor picks the mutation, shows it red, and reverts it.

Rejected on the way:

- a pushed screen whose build throws: never reaches the catch;
- a throwing `NavigatorObserver`: wedges the real navigator;
- a push seam in `lib/`: out of a test-only task.

## Files to Modify

```yaml
mobile/test/notes/list/notes_list_selection_test.dart:
  the refusing navigator, a pump helper that hosts the list under it,
  and the tests for claims 1-3, in the group 'the destinations'
mobile/doc/architecture/notes-list.md:
  only per veto row 5: one trap heading under the page's pause section
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the refusing navigator and its pump helper in the test file.
3. Write the tests for claims 1-3, named after the behaviour.
4. Show each red with what it guards taken out of `lib/`; revert.
5. Per row 5: confirm a throwing build leaves `push` unthrown, then
   write the trap.
6. Run the checks under Definition of done.

## Boundaries

- **No edit under `mobile/lib/` is kept**; a mutation to show a test
  red is reverted before the commit. If a claim fails on the unchanged
  tree, the list says something wrong: stop, keep the test, and report
  it as a finding with the test's output. Do not fix it here.
- **T062's four tests and `_pumpOver` keep their steps and callers.**
  A new helper is added beside them, not merged into them.
- **No change under `mobile/test/support/`.** The refusing navigator is
  this file's fake, not the shared core fake's.
- **No new dependency**, no mocking package.
- **The sentence is asserted as the literal in `_runCovered`**; no
  sentence is moved or reworded (`T063`).
- **Docs: only the trap of row 5**, nothing else in `notes-list.md`.

## Definition of done

Product checks, from `mobile/`:

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
```

and, if the trap of row 5 is written, `cairn arch check`.

Assumptions about the tree at b7895fdc:

- The sentence appears once in `mobile/`, at
  `notes_list_screen.dart:345`, and in no test.
- `NotesListScreen` reaches the navigator only through
  `Navigator.of(context)` for its own pushes.
- `NavigatorState` and `Navigator` can be subclassed, and a
  `Navigator` builds its first route without calling `push`.
- The list builds under a nested navigator inside `MaterialApp`: its
  `ScaffoldMessenger` is `MaterialApp`'s, above both navigators.
- `_Keep.changedElsewhere()` raises a `ViewChanged` the list redraws on.

## Risks

- **A claim could pass for the wrong reason.** A snack bar found by
  text cannot tell one `_say` from two identical ones (row 4); a
  `SEVERE` count over the whole test also counts records not from the
  failure. Show claim 3 red as well as claim 1.
- **The nested navigator could change what the list draws** (the
  drawer, back). The tests tap a card only; a drawer step under the
  refusing navigator is not needed.
- **The `+` path leaves an empty note behind** when its push fails:
  the note is made before the editor that would discard it. Out of
  scope; push throws only on a bug. Name it under "Noticed" if seen.
