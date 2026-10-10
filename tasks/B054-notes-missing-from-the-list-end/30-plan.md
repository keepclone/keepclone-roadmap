# B054 plan: prove the list ends whole when notes go mid-read

## The task's shape (lead decision, 2026-10-10)

As filed, the task asked for a second read whenever a window comes back
shorter than its count. The hole that read would fill does not exist
(description, Context, points 1-3). The lead chose A; cancelling the
task (B) is left to the maintainer, who placed it in v2.1.

| Option | For | Against |
| --- | --- | --- |
| **A (chosen)**: reshape into a test and a comment | Holds the heal path, which no test drives today; the trap stops a reviewer re-filing the same finding | A task whose product change is nil |
| B: cancel `B054` (the maintainer's call) | Cheapest; the comment is already right in substance | The race stays untested, and the next review files it again |
| C: keep the first shape, a bounded second read | Guards against a core that breaks its own event contract | Sends the event's count and window twice on every short window, the cost `B052` removed; its test needs a core that shrinks without raising an event, which the real core never does (`B052` veto row 4, same argument); adds an attempt counter to the notifier |

## Open to veto

| # | Default taken | Rejected alternative |
| --- | --- | --- |
| 1 | `depends_on: [B052, B053]`; written against main plus both, rebased onto `B053` | Depend on `B052` only: `B053` changes the recovery path the third claim drives, and both edit the same test file and `notes-list.md` |
| 2 | The reason goes in a trap in `notes-list.md`, bound to `open_notes_view.dart`, plus a rewritten `_spliced` comment | Comment only: `cairn context` would not hand it to the next reviewer, which is how this task came about |
| 3 | No ADR: the claim rests on the core's existing event contract, recorded in `application-api.md` | An ADR "a shell trusts the view's events": that contract is already the core's documented API |
| 4 | Scores: `impact` 5 → 2, `ease` 6 → 9, ICE 144; `evidence_confidence` stays 9 (no test drives the race, a review misread it) | Keep the filed scores: they were for a lost-notes defect that is not there |
| 5 | Title "Prove the notes list ends whole when notes go while it is read" | Keep "Fill in notes missing from the end of the list": it states a defect that does not happen |
| 6 | No phone or emulator step: nothing the person sees changes | A device run deleting notes during a sync: the race is too narrow to provoke by hand |

## Analysis

Symbols, not lines: `B052` and `B053` move them.

- `_redraw` reads `ViewCount`, computes `_toFetch`, reads `ViewWindow`,
  then `_spliced(window.from, fetched, length: count)`.
- `_spliced` fills each position from the window, else from the held
  `_cards`, else breaks. The comment says "the range that moved it is
  already on its way".
- The core's `View::window` (`core/crates/keepclone-core/src/
  application/views.rs`) answers `skip(offset).take(count)`: a short
  window stops at the view's new end. So the break comes at or after
  that end; held cards past it are dropped by the next draw's splice.
- `application-api.md`, "The projection, and how a range is computed":
  `reproject` raises one `ViewChanged` per open view per command or
  pass whose cards moved, over both lengths. A view's cards change only
  there (and in a failed view's walk, which raises its own event).
- `_followed` unions the event into `_pending`; `_drain` (after `B052`)
  draws it, during the running drain or in a new one. Over the bridge
  the event and the window reply travel on different channels, so
  either can land first.
- `_toFetch` sets `to = count` when `count > _cards.length`, so the
  event's draw reads every position the held list lacks.
- After `B053`, `_recoverFrom` keeps the dropped view's cards through
  the re-opened view's draw. A short window there leaves dropped-view
  cards past the new end until the re-opened view's event is drawn
  (`B053`'s Risks name this as `B054`'s).
- The test fake `_Account.windowReachesOnly` shrinks the window
  without an event or a new count. It serves the archive-clamp test (a
  frame between the short window and the event's draw); it is not the
  race.

## Implementation strategy

1. Tests in `open_notes_view_test.dart` that drive the real race: the
   count answered under one state, the core shrinking and raising the
   `ViewChanged` its `moved_range` would raise, then the window
   answered under the new state. `WithholdingCore` answers each command
   as the core stood when it was sent, so holding the count lets the
   test change the account before the window is sent.
2. Rewrite the `_spliced` comment to give the reason: the window
   stops at the new end, the move's event is on its way, `_toFetch`
   reads the rest.
3. Add a trap to `mobile/doc/architecture/notes-list.md`, a heading
   that states the claim ("A window shorter than its count needs no
   second read"), a `trap:` block binding `open_notes_view.dart`, then
   the three points and the cost of a second read. Format:
   `doc/architecture/traps/schema.yml`.

Rejected: a production change of any kind (option C above).

## Files to modify

| File | Why |
| --- | --- |
| `mobile/test/notes/list/open_notes_view_test.dart` | the claims below |
| `mobile/lib/notes/list/open_notes_view.dart` | `_spliced`'s comment only |
| `mobile/doc/architecture/notes-list.md` | the trap |

## Task checklist

1. Rebase onto `B053`; check the assumptions below.
2. Write the tests. Each must fail against a probe that breaks what it
   guards (for example `_toFetch` without its widening, or `_followed`
   dropping the event); revert the probe.
3. Rewrite the `_spliced` comment.
4. Add the trap; check `cairn context mobile/lib/notes/list/
   open_notes_view.dart` names it and `cairn arch check` is clean.
5. Run the product checks.

Claims each test must prove:

- First draw: the count says N, notes at the end go before the window,
  the event arrives. The list ends with the cards the core now holds,
  and after the first window the core is asked one count and one
  window, for the event's range.
- The same when the event lands before the short window's answer and
  when it lands after; both orders reach the shell over the bridge.
- Notes go from the middle while a list of N is held and a window over
  part of it is in flight: the list ends at the new count and every
  position carries the card the core now reads, none of the old ones.
- After `B053`: a re-opened view whose window comes back short ends at
  the re-opened view's count once its event is drawn, with no card of
  the dropped view left.

## Boundaries

- No behaviour change in `OpenNotesView`. `_spliced`'s logic, its
  break, `_toFetch`, `_redraw`, `_drain`, `_followed` and the
  generation check stay as they are; only `_spliced`'s comment changes.
- `_recoverFrom` is `B053`'s; `open`, `_drain` and the pause methods are
  `B052`'s. Do not edit them.
- `test/support/` (`FakeCoreClient`, `WithholdingCore`) is shared:
  extend the test file's own `_Account` instead.
- Keep `_Account.windowReachesOnly` and the archive-clamp test: they
  cover the frame between the short window and the event's draw.
- `notes_list_screen.dart`, `trash_view.dart` and the card widgets and
  metrics stay untouched. `B055` and `B056` (card pictures, a long
  title) are card tasks; nothing here touches a card.
- Nothing under `core/`: the event contract is read, not changed.
- No new dependency.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No phone or emulator step.

Assumptions about the tree (after `B053`):

- `_spliced` still breaks where neither the window nor the held list
  fills a position; `_toFetch` still widens to the count.
- `B053` dropped the reset of `_cards` in `_recoverFrom`.
- `WithholdingCore` answers as the inner core stood at send time.
- `View::window` still answers `skip(offset).take(count)`, and
  `reproject` still raises over both lengths.
- `notes-list.md` has no trap or claim about short windows yet.

## Risks

- **A test that passes without the race.** If the account changes
  before the count is sent, both answers agree and nothing is tested.
  Shows as a test that still passes with `_toFetch`'s widening removed.
- **A core path that moves a view without an event.** Then the
  premise breaks and option C is right. Shows as a `reproject` or
  `readable` path in `application.rs` that changes `placed` and raises
  nothing; stop and report it rather than write the trap.
