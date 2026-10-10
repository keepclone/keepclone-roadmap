# B052 result

## Commit

```text
fix(notes): load the notes list once when a change arrives while it opens

The first draw of a view ran beside the drain rather than through it,
so a change that landed while it ran started a second whole count and
window. A second open() was answered at once, before anything was
drawn. Every draw now goes through one drain; a caller arriving while
it runs is answered when it ends, and a pause holds the first draw too.

Closes B052
```

Committed on `fix/B052-notes-list-loads-once-while-opening` with the
lead's permission, tip `4e846639` on main `a97739c6`. Steps the lead's brief took over: `roady task start`
and `roady task review` (not run here), and the store commit.

## Summary

`OpenNotesView` (the notes list's holder of one core view) drew its
first window by calling `_redraw` itself, outside `_drain`, the loop
that runs one draw at a time. A `ViewChanged` during that draw found no
drain running and started a second full load. Now:

- `open()` puts the whole view into the pending range and draws through
  `_drain()`.
- `_drain()` holds a `Completer`'s future while it runs; a caller that
  arrives meanwhile gets that future, so `open`, `resume` and `retry`
  are answered when their range is drawn, stopped with a trouble, or
  held by a pause.
- A second `open()` while one is in flight gets the first open's
  future, which completes after its first draw.
- `open()` on a view already open still returns at once (veto row 3).

Where to look: `_drain()` and `open()`/`_openThenDraw()` in
`open_notes_view.dart`. The rest of the class is untouched.

## Acceptance Criteria

| Criterion | Evidence | Result |
| --- | --- | --- |
| A change during the first draw sends nothing until that draw lands, then is drawn once for its range | test `a change that lands during the first draw waits for it, then costs only the range it named`: 2 commands while the first count is held; afterwards exactly `ViewWindow(0,3)`, `ViewCount`, `ViewWindow(3,1)`. Fails on base: 3 commands sent while the count is held | pass |
| The list ends up showing the change | same test: cards `note-0` to `note-3`, the fourth arriving only through the second draw | pass |
| A second `open()` in flight completes only once its view is drawn or stopped | test `a second open while one is in flight is answered once the view is drawn`: not answered while held; answered with 2 cards drawn. Fails on base: answered at once with 0 cards | pass |
| `open()` completes only once its first draw landed, stopped or was held by a pause, also while a draw of the replaced view runs | test `showing another view while the old one is drawing is answered once the new one is drawn`: answered with the new view's 1 card. Passes on base (the base draws directly); fails against a gate that returns at once when busy (0 cards). Test `a view opened under a pause is drawn once the last pause is lifted`: `open` completes with only `OpenView` sent; count and window go out after the second resume. Fails on base: 3 commands under the pause. The existing `a core that answers nothing` and `a refusal that is not a missing view` tests cover the stopped case | pass |
| A change that arrives as a draw finishes is still drawn | test `a change raised as a draw lands is still drawn` (raised from the listener the last draw notifies): 3 cards. Passes on base; fails against a gate freed one `await` late (2 cards). Test `a resume with nothing to draw leaves later changes drawn`: fails against `_draining ??= _drainLoop()` (2 cards) | pass |
| `fvm flutter analyze` and `fvm flutter test` are clean | analyze: no issues; test: 2162 passed | pass |

The broken-gate runs were temporary edits to `_drain`, reverted before
the final runs; outputs are in the scratchpad as `B052-variant-a.txt`,
`-b`, `-c`, and the base run as `B052-base-tests.txt`.

## Changes

| File | What it now does |
| --- | --- |
| `mobile/lib/notes/list/open_notes_view.dart` | `open()` takes `_opening` (a future) before any work and completes it after the first draw; `_openThenDraw()` clears `_opening` when `OpenView` answers, sets the whole view pending and awaits `_drain()`; `_drain()` is awaitable to its end and frees the gate with no `await` after its last check |
| `mobile/test/notes/list/open_notes_view_test.dart` | six new tests for the plan's claims; `a destination chosen while the first open is in flight wins` re-arranged to release the held answers before awaiting `showAnother`, same claim; helpers `_moved` and `_settled` |
| `mobile/doc/architecture/notes-list.md` | lifecycle SD shows the first draw through the drain; a fifth claim, "every draw goes through one drain"; a trap, "The drain is freed in the same step as its last check", bound to `open_notes_view.dart`, naming the two ways the gate loses a range (one change missed until the next; every later change dropped); the in-flight destination paragraph says when the second choice is answered |

## Tests

| Check | Result |
| --- | --- |
| `cd mobile && fvm dart format .` | 0 changed |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | 2162 passed, 0 failed (at `4e846639`) |
| `cd mobile && fvm flutter test test/notes/list/open_notes_view_test.dart` | 35 passed |
| `cairn arch check` | no findings; `cairn context open_notes_view.dart` names the new trap |

No device step: nothing the person sees changes.

## Documentation

Updated `mobile/doc/architecture/notes-list.md` as above, and the doc
comments on `open()`, `_drain()`, `_draining` and `_opening`. Left
alone: the "How much of the view is asked for" section, still true.

## Boundaries kept

`_recoverFrom` (B053), `_spliced` (B054), `_redraw`, `_toFetch`,
`_stillHolds`, `showAnother`, the pause methods,
`notes_list_screen.dart`, `trash_actions.dart` and `test/support/` are
unchanged.

## Follow-up

None.

## Noticed

- `_drain`'s old comment said a second drain would "splice the older
  answer over the newer"; under `CoreClient`'s order contract it cannot,
  so the comment now names the cost only (two commands sent twice).
