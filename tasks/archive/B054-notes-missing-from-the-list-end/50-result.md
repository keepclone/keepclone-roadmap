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
the window's answer can land in. A seventh pins what reads a failed
view that grew: the widening in _toFetch, since the walk that
rebuilds it raises no event. A trap in notes-list.md and the two
comments give the reasons.

Closes B054
```

Committed on `test/B054-notes-missing-from-the-list-end`, tip
20335c8f (accepted as de64d9a1, the lead's rebase onto be168c67, no conflict; analyze, format, the suite (2201 passed) and cairn arch check run again by the lead), rebased onto f7f7c30f, with the lead's permission. Steps
the lead's brief took over: `roady task start`, `roady task review`
and the store commit.

## Summary

No behaviour changes. `OpenNotesView` gets seven tests: six in the
group "a list read across a change ends whole", and "a view whose
update failed is read whole, notes added during the fault included".
Two comments are rewritten (`_spliced`'s break, `_toFetch`), and a trap
in `mobile/doc/architecture/notes-list.md` is bound to
`open_notes_view.dart`.

Two things read the tail of a list, and the trap names both:

| Case | What reads the tail |
| --- | --- |
| the view moves between the count and the window | the move's event: its range runs over both lengths, so it names every position past the short end |
| a view whose update failed, and grew during the fault | `_toFetch`'s widening to the count: the failed update's event covers only the old length, and the count that follows walks every note and raises nothing |

The shell has no guard for a core that shortens a view without an
event; the trap says so.

## Acceptance Criteria

How the race tests drive it: `WithholdingCore` holds the `ViewCount`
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
| No behaviour of `OpenNotesView` changes | `git diff f7f7c30f -- mobile/lib` | two hunks, comment lines only |
| analyze and test clean | gates below | clean |

Each new test can fail (probes in `open_notes_view.dart`, reverted):

| Probe | Result |
| --- | --- |
| `_followed` drops the change's own event (`if (event.from == 3 \|\| event.from == 1) return;`) | the 6 race tests red: first-draw tests on the command list (`Actual: ()`); held-list tests on the cards (`at [<1>] is 'note-1 v1'`); re-open tests on the cards (dropped view's `note-3 v1, note-4 v1` left) |
| a second read on a short window (an extra `ViewCount` when `fetched` is short), the filed task's first shape | the 6 race tests red on the command list (`has more elements than expected`) |
| `_toFetch` without its widening | the failed-view test red, alone in the file (`Actual: ('note-0 v1', …, 'note-4 v1')`, `has too few elements`); the race tests stay green, as the trap says |

The first-draw tests' card assertion alone does not fail under the
dropped-event probe: with notes gone from the end, the short window
already ends at the core's new end. Their command assertion is what
fails.

## Changes

| File | Now |
| --- | --- |
| `mobile/test/notes/list/open_notes_view_test.dart` | `_Account` holds note ids in view order, with `deletes`, `edits` and `titles` (each card's title as the core reads it now); `_Landing` and two helpers stage the race; the group of six race tests and the failed-view test. Existing tests unchanged and passing |
| `mobile/lib/notes/list/open_notes_view.dart` | `_spliced`'s comment at the break and `_toFetch`'s doc comment give the reasons and point to the trap |
| `mobile/doc/architecture/notes-list.md` | trap "A window shorter than its count needs no second read", under "The view's lifecycle" |

## Tests

| Check | Result |
| --- | --- |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm dart format .` | 249 files, 0 changed |
| `cd mobile && fvm flutter test` | 2200 passed, 0 failed (the seven new ones among them) |
| `cairn arch check` | no findings |

No phone or emulator step (plan, veto row 6).

## Documentation

- Added the trap in `notes-list.md`. Left the "Five claims" list
  above it and the Archive paragraph alone: both stay true, and the
  Archive clamp is the frame the trap names.
- `_toFetch`'s doc comment called the widening a floor no grown view
  needs; it now names the case it serves (the lead allowed this
  comment-only change in review round 1).
- No ADR (veto row 3): the reason is the core's documented event
  contract in `core/doc/architecture/application-api.md`.

## Follow-up

None.

## Noticed

- `archivedCount`'s doc comment says "until the range already on its
  way redraws it"; true, and now backed by the trap.
