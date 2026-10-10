# Result

## Commit

```text
test(notes): prove the list ends whole when notes go while it is read

A review read the short list drawn when notes go between a view's
count and its window as notes lost for good. They are not: the
window stops at the view's new end, and the move's own ViewChanged,
over both lengths, is drawn next. Nothing tested that, and the
comment did not say why, so the next reader could add a second read
on every short window.

Six tests pin that path, three cases in both orders the event and
the window's answer can land in. A trap in notes-list.md and the
comment at the break give the reason.

Closes B054
```

Committed on `test/B054-notes-missing-from-the-list-end` with the
lead's permission. Steps the lead's brief took over: `roady task
start`, `roady task review` and the store commit.

## Summary

No behaviour changes. `OpenNotesView` gets six tests in the group "a
list read across a change ends whole", a rewritten comment at
`_spliced`'s break, and a trap in `mobile/doc/architecture/notes-list.md`
bound to `open_notes_view.dart`. A reviewer should look at the tests'
setup (does each really straddle a change between the count and the
window?) and at the trap's three points.

One correction to the description: the tail is read because the
change's event names it (its range runs over both lengths), not
because `_toFetch` widens to the count. The widening is a floor no
race the core can produce reaches; no test in the suite drives it.

## Acceptance Criteria

How the tests drive the race: `WithholdingCore` holds the `ViewCount`
answer (given as the core stood when it was sent), the test then
deletes notes from the fake account, and the window is sent under the
new state. The change's `ViewChanged` is raised with the range the
core's `moved_range` gives, once before the window's answer lands and
once after.

| Criterion | Evidence | Shows |
| --- | --- | --- |
| A list whose notes go between its count and its window ends with the cards the core holds afterwards, each as the core reads it, and asks nothing beyond the event's draw | tests "when notes at the end go before the first window, the event landing before / after the window answers" | pass; cards equal `account.titles`; after the short window the core is sent exactly `[ViewCount(view-1)]` |
| The same with cards already held | tests "when notes in the middle go while a window over a held list is out, …" (both orders) | pass; cards `note-0 v1, note-3 v1, note-4 v2, note-5 v1`; after the window, exactly `[ViewCount, ViewWindow(offset 1, count 3)]` |
| The same on the draw after a re-opened view | tests "when notes at the end go before a re-opened view's window, …" (both orders) | pass; cards `note-0..2 v2`, none of the dropped view's `v1`; after the window, exactly `[ViewCount(view-2)]` |
| The comment and `notes-list.md` say why; the next reader of `open_notes_view.dart` is pointed to it | `cairn context mobile/lib/notes/list/open_notes_view.dart` | lists "A window shorter than its count needs no second read" under traps and its anchor under read next; on the base it is absent |
| No behaviour of `OpenNotesView` changes | `git diff d0b92e99 -- mobile/lib` | one hunk, comment lines only |
| analyze and test clean | gates below | clean |

Each new test can fail (probes in `open_notes_view.dart`, reverted):

| Probe | Result |
| --- | --- |
| `_followed` drops the change's own event (`if (event.from == 3 \|\| event.from == 1) return;`) | 6 of 6 red: first-draw tests on the command list (`Actual: ()`); held-list tests on the cards (`at [<1>] is 'note-1 v1'`); re-open tests on the cards (dropped view's `note-3 v1, note-4 v1` left) |
| a second read on a short window (an extra `ViewCount` when `fetched` is short), the filed task's first shape | 6 of 6 red on the command list (`has more elements than expected`) |
| `_toFetch` without its widening | 0 red, in the whole suite (2191 passed): see Follow-up |

The first-draw tests' card assertion alone does not fail under the
dropped-event probe: with notes gone from the end, the short window
already ends at the core's new end. Their command assertion is what
fails.

## Changes

| File | Now |
| --- | --- |
| `mobile/test/notes/list/open_notes_view_test.dart` | `_Account` holds note ids in view order, with `deletes`, `edits` and `titles` (each card's title as the core reads it now); `_Landing` and two helpers stage the race; the new group of six tests. Existing tests unchanged and passing |
| `mobile/lib/notes/list/open_notes_view.dart` | `_spliced`'s comment at the break gives the reason and points to the trap |
| `mobile/doc/architecture/notes-list.md` | trap "A window shorter than its count needs no second read", under "The view's lifecycle" |

## Tests

| Check | Result |
| --- | --- |
| `cd mobile && fvm dart format .` | 1 file reformatted (the test file), then clean |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | 2191 passed, 0 failed (the six new ones among them) |
| `cairn arch check` | no findings |

No phone or emulator step (plan, veto row 6).

## Documentation

- Added the trap in `notes-list.md`. Left the "Five claims" list
  above it and the Archive paragraph alone: both stay true, and the
  Archive clamp is the frame the trap names.
- No ADR (veto row 3): the reason is the core's documented event
  contract in `core/doc/architecture/application-api.md`.

## Follow-up

- `_toFetch`'s widening to the count is driven by no test in the
  suite; removing it leaves 2191 tests green. A test would need a
  core that changes a view without an event naming the change, which
  the real core does not do (the reason option C was rejected), so it
  is not added here. Whether the widening should be tested, or is
  reachable at all, is for the maintainer; not filed.

## Noticed

- `archivedCount`'s doc comment says "until the range already on its
  way redraws it"; true, and now backed by the trap.
