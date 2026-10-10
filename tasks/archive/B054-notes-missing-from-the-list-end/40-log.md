# Log

- 2026-10-10 lead: the preparer reported a signal: "the defect it was filed for does not happen" (the short window stops at the view's new end and the core's ViewChanged over both lengths reaches B052's drain). Lead decision, no RFC: option A, pin the heal path with tests and a trap; cancelling (B) is the maintainer's call, who placed the task. Retitled and re-scored by the preparer.

## Execution (2026-10-10)

Branch `test/B054-notes-missing-from-the-list-end`, cut from d0b92e99
(main with B052 and B053). Under a lead: the lead runs `roady task
start` and `roady task review` and commits the store; this session
committed the code with the lead's permission.

Assumptions in 30-plan.md, checked against d0b92e99:

| Assumption | Held | What showed it |
| --- | --- | --- |
| `_spliced` breaks where nothing fills a position; `_toFetch` widens to the count | yes | `open_notes_view.dart` |
| `B053` dropped the reset of `_cards` in `_recoverFrom` | yes | `_recoverFrom` sets only `_viewId` before its redraw |
| `WithholdingCore` answers as the inner core stood at send time | yes | `send` calls `inner.send` at once and holds only the hand-over |
| `View::window` is `skip(offset).take(count)`; `reproject` raises over both lengths | yes | `views.rs` `window`; `application.rs` `follow`: `moved_since` or `(0, held)` on a failure |
| `notes-list.md` has no short-window trap | yes | read in full |

Risk "a core path that moves a view without an event": not found.
Every change to a view's `placed` is in `follow` (raises its move, or
`(0, held)` when the update fails) or in `readable`'s walk of a failed
view, which raised its event when it failed. `ViewCount` and
`ViewWindow` both go through `readable`.

Plan corrections:

- Claim 1 expected "one count and one window, for the event's range"
  after the first window. With notes gone from the end, the event's
  range lies past the new end, so its draw sends one `ViewCount` and no
  window. The test asserts exactly that.
- Checklist step 2 named "`_toFetch` without its widening" as a probe.
  No test in the suite fails without it (2191 passed under that probe),
  the new ones included. The reason: the change's event runs over both
  lengths, so its range already names every position past the short
  end. Description point 3 credits the widening with reading the tail;
  the trap and the `_spliced` comment give the range as the reason and
  call the widening a floor. The probes that do fail the tests are the
  event not drawn and a second read on a short window (50-result.md).
- The first probe, "`_followed` drops every event", also dropped the
  events two tests use to set up the race, so they failed at setup and
  not at their claim. Narrowed to dropping only the change's own event.

## Review round 1 (2026-10-10, reviewer)

Read at 530e01f9 (base d0b92e99), in a detached worktree. Exit: back.

Gates, run by the reviewer:

| Check | Result |
| --- | --- |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm dart format .` | 249 files, 0 changed |
| `cd mobile && fvm flutter test` | +2191, all passed |
| `cairn arch check` | no findings |
| `cairn context mobile/lib/notes/list/open_notes_view.dart` | lists the trap under traps and its anchor under read next |

Mutations, each reverted:

| Probe | Result |
| --- | --- |
| `_followed` drops the change's own event (`event.from == 3 \|\| event.from == 1`) | the 6 new tests red, plus "a view that shrank drops the cards it left behind" and "a change that lands during the first draw…" |
| a second `ViewCount` after a window shorter than asked | the 6 new tests red, nothing else |
| `_toFetch` without its widening, whole view test file | no existing test red (matches the log) |

Boundaries hold: `git diff d0b92e99 --stat` touches only the test
file, `notes-list.md` and `open_notes_view.dart`; the hunk in `lib` is
the `_spliced` comment alone. `test/support/` and `core/` untouched, no
new dependency, the archive-clamp test kept. Veto rows 1-6: none
contradicted.

Paper check of the three cases against `open_notes_view.dart`, with
`View::window` = `skip(offset).take(count)` and `moved_range` over both
lengths: each sends exactly what the tests assert, in both orders, and
the cards are the core's. Correction 1 (the end case sends one count
and no window) is right: the event's range is clamped to the new count
and comes out empty.

Findings:

1. (medium) The widening in `_toFetch` is reachable from the real core,
   so the trap's last paragraph and the result's Follow-up are wrong
   where they say "no race the core can produce needs it" and ask
   whether it "is reachable at all". The path: a view's update fails,
   and `follow` (`application.rs`) raises `ViewChanged(0, held)` over
   the old length only. The shell's `ViewCount` then reaches
   `readable`, which walks every note and replaces the cards with no
   event (`application-api.md`, "Every read of a failed view tries
   again"). If notes were added during the fault, the count is larger
   than `held`, and only the widening reads the positions past `held`.
   Without it the list stays short with no event on its way: the
   defect this task was filed for, on another path. Shown by a probe
   test (reverted): `_Account(cards: 5)`, open, `holds(cards: 7)`,
   `_moved(account, 0, 5)`, expect 7 cards. At the tip: passes. With
   the widening line removed: `Expected: <7> Actual: <5>`. The trap
   calls the widening "a floor under this contract and not part of
   it", which invites the next reader to remove it, the opposite of
   what the task is for. Point 1's "A view's cards change only when a
   command or a pass reprojects it" is false for the same reason (a
   read walks a failed view). Wanted: the trap says which case the
   widening serves; a test pins it (in the same test file, no
   behaviour change; this answers the result's open Follow-up).
   `_toFetch`'s own doc comment ("A view that grew names its new
   positions, so the widening is a floor") is wrong in the same way
   but is outside the Boundaries; the lead decides whether it may be
   corrected here.
2. (low) The trap does not say plainly that the shell has no guard of
   its own for a core that shortens a view and raises no event: the
   list would stay short until an unrelated change. Shown by a probe
   test (reverted): `_Account(cards: 5)..windowReachesOnly = 3`, open,
   expect 5 cards: `Expected: <5> Actual: <3>`, at the tip; no test in
   the suite notices this, and the archive-clamp test accepts a short
   list. One sentence would make the dependency on the core's contract
   explicit.

Correction 2 (the suggested mutation fails no test) is right for the
race between count and window: the move's range runs from at or before
the new end to the old end, so it names every position past the short
end. The general claim built on it is not (finding 1).

Description point 3: for the race, it credits the widening where the
event's range does the work; correct it to say the range reads the
tail. It should not say the widening is unneeded: it is what reads a
failed view that grew (finding 1). The store edit is the lead's.

Criteria:

| Criterion | Shown |
| --- | --- |
| end case, cards the core's, nothing beyond the event's draw | yes: tests pass; the two probes turn them red |
| held list | yes: same |
| re-opened view | yes: same |
| `_spliced` comment and `notes-list.md` say why; reader pointed there | partly: pointed there (cairn context); the `_spliced` comment is true for the race; the trap's paragraph on the widening is false (finding 1) |
| no behaviour change | yes: comment-only hunk |
| analyze and test clean | yes |
- 2026-10-10 lead: review round 1 at 530e01f9, exit back, 2 findings (medium: the widening in _toFetch serves a real case, a view whose update failed and grew while the rebuilt view raises no event; the trap, the result's Follow-up and description point 3 say the reverse; the reviewer's probe goes red without the widening; low: the trap does not say the shell has no guard for a core that shortens a view without an event). Lead: the _toFetch comment may change too, a comment only, so the docs come out true; description point 3 corrected by the executor as store text. No RFC. The reviewer ran the gates, three mutations and two probes in its worktree.
- 2026-10-10 executor, review round 1 answered; rebased onto f7f7c30f with no conflict, new tip 20335c8f (one commit, `Closes B054`).
  - Finding 1: the reviewer is right. My analysis missed that `follow`'s failure event covers the old length only and that `readable`'s walk raises nothing. Added the test "a view whose update failed is read whole, notes added during the fault included". It goes red without the widening (`has too few elements`, 5 cards of 7) and alone in the file does so. The trap now names the case the widening serves; "no race the core can produce needs it" and "a floor … not part of it" are gone, and point 1 no longer says a view's cards change only on a reprojection. `_toFetch`'s doc comment rewritten (comment only, as the lead allowed). The result's Follow-up is now none.
  - Finding 2: the trap now says the shell has no guard for a core that shortens a view and raises no event.
  - Store: description point 3 corrected (the event's range reads the tail in the race; the widening reads a failed view that grew). Point 1 carried the same false "only" claim as the trap's point 1 and is corrected with it.
  - Gates after the rebase: analyze no issues; format 249 files, 0 changed; test 2200 passed; `cairn arch check` no findings.
- 2026-10-10 reviewer, review round 2 at 20335c8f: exit accept. Findings 1 and 2 closed: without the widening line, the whole suite has one red test, "a view whose update failed is read whole, notes added during the fault included" (mutation reverted). The trap names the failed-view case and has the no-guard sentence. The `_toFetch` comment is true. `git diff f7f7c30f -U0 -- mobile/lib` shows comment lines only. `fvm flutter test` passed all 2200. Description points 1 and 3 are now true.
- 2026-10-10 lead: review round 2 at 20335c8f, exit accept, 0 findings; rebased onto be168c67 in agent1, no conflict, tip de64d9a1, shell gates run again (2201 passed). Accepted. Cancelling the task (option B) was left to the maintainer, who placed it; the work pins the heal path.
