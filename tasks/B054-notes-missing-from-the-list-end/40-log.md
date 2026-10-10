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
