# B052 log

## Execution

Branch `fix/B052-notes-list-loads-once-while-opening`, cut from main
`17dc452d`, under a milestone lead. The lead's brief took over the
status changes (`roady task start`, `roady task review`) and the store
commit; the code commit is made on the task branch with the lead's
permission.

### The plan's assumptions, checked against the tree

| Assumption | Held? | What showed it |
| --- | --- | --- |
| `open()` is called only from `_start` (:211) and `showAnother`, which the screen calls at :748 and :791; no caller does anything after awaiting it | yes | `grep` for `.open(` and `showAnother(` under `mobile/lib`; each call is the last statement of its method |
| `_drain()` is called only from `_followed`, `resume` and `retry` | yes | `open_notes_view.dart` :247, :279, :305 |
| Only `open_notes_view_test.dart` drives `OpenNotesView` directly | yes | `grep OpenNotesView(` under `mobile/test`: that file alone; the screen builds its own at `notes_list_screen.dart:73` |
| `a destination chosen while the first open is in flight wins` is the one test that awaits `showAnother` while every answer is held | yes | the other `showAnother` and `open` awaits in the file run against an unheld core, or hold only the old view's count |
| No branch in flight touches `open_notes_view.dart` or `notes-list.md` | yes | `git diff --stat 17dc452d...<branch>` over the list files is empty for the four unmerged branches, `U015` and `B167` among them |

### What the base showed

The six new tests ran on the unchanged `open_notes_view.dart` first.
Three failed, as the plan expected: the change during the first draw
(3 commands sent where 2 were expected), the second `open()` (answered
with 0 cards drawn), and the view opened under a pause (3 commands
where 1 was expected). The other three pass on the base, because the
base has no awaitable gate to get wrong. Each was run against a broken
gate of the shape it guards, and failed there:

| Test | Broken gate it was run against | Failure |
| --- | --- | --- |
| showing another view while the old one is drawing | `_drain` returns at once when a drain runs | answered with 0 cards drawn, expected 1 |
| a change raised as a draw lands | gate cleared one `await` after the drain's future completes | 2 cards, expected 3 |
| a resume with nothing to draw | `_draining ??= _drainLoop()` | 2 cards, expected 3 (and four older pause tests failed too) |

### The `??=` shape is a trap, not just a risk

The plan's two risks named a gate freed late and a gate left busy. The
second has a concrete Dart cause that is easy to write: an `async`
function runs without a pause up to its first `await`, so
`_draining ??= _drainLoop()` with nothing to draw clears the field in
`finally` before `??=` stores the finished future. Recorded as a trap
in `mobile/doc/architecture/notes-list.md`, bound to
`open_notes_view.dart`; `cairn context` now names it.

### `_opening` is cleared at the answer, not at the draw

The flag that says "an open is in flight" has to clear when `OpenView`
answers, because a destination chosen during the first draw must open
a view of its own (`showAnother` clears the id, and the open in flight
would not open the new pair). The second caller still waits for the
draw, so `_opening` holds a `Completer`'s future that completes after
the draw, while the field itself is cleared at the answer. Taken before
any work starts, so an open whose `OpenView` fails without a pause
cannot leave it set.

## Review round 1 (reviewer, 2026-10-10)

Read at the branch tip `1bb48220`, base `17dc452d`, in the reviewer's
own worktree. Exit: **back**, for finding 1 only.

### Gates, run

| Check | Result |
| --- | --- |
| `cd mobile && fvm dart format .` | 248 files, 0 changed |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | +2146, all passed |
| `cairn arch check` | no findings |
| `cairn context mobile/lib/notes/list/open_notes_view.dart` | names "The drain is freed in the same step as its last check" |

### The new tests, on the base and under mutation

Each change was made in `open_notes_view.dart`, run against
`test/notes/list/open_notes_view_test.dart`, and reverted.

| Change | Red tests |
| --- | --- |
| the base file (`17dc452d`) | change during the first draw (3 sent, 2 expected); second open (answered with 0 cards); view opened under a pause (3 sent, 1 expected) |
| `open()` calls `_redraw` itself, as at the base | change during the first draw; view opened under a pause |
| `_drain` returns at once when busy | showing another view while the old one is drawing (0 cards, 1 expected) |
| gate freed one `await` after `drained.complete()` | a change raised as a draw lands (2 cards, 3 expected) |
| `_drain() => _draining ??= _drainLoop()` | a resume with nothing to draw; view opened under a pause; three older pause tests |

### Cases worked through at the tip, with probe tests (discarded)

| Case | Outcome |
| --- | --- |
| change during the first draw | unioned into `_pending`, `_drain` answers the running future; drawn after, for its range |
| second `open()` while `OpenView` is held | answered after the draw (the new test) |
| second `open()` after `OpenView` answered, count held | answered at once with 0 cards: `_viewId` is set, so veto row 3's no-op path (probe) |
| pause before the first draw, then resume | `open` completes with only `OpenView` sent; drawn at the last resume |
| change in the step of the drain's last check | cannot interleave: the check and the clear run in one synchronous step |
| refused count during the first draw, with a change pending | `open` returns; `isOpen` true, `trouble` refused, one more `ViewCount` for the pending range; `retry` draws all 3 (probe) |
| dispose during the first draw | `open` returns; `view-1` closed (probe) |
| refused `OpenView` with a second `open` waiting | both return, `trouble` coreIsGone (probe) |
| two destinations during the old view's first draw | all three calls return; `view-1`, `view-2` closed, `view-3` drawn (probe) |
| gate locked for good, caller that hangs | no path: the gate is taken and freed in `try`/`finally` around the loop; a wait lasts only as long as a core answer, as at the base |

### Criteria

| # | Shown | By |
| --- | --- | --- |
| 1 | yes | the first new test; red on the base and with `_redraw` called directly |
| 2 | yes | same test, `note-0` to `note-3` |
| 3 | yes, for the `OpenView` phase | the second-open test; for the draw phase see note A |
| 4 | yes | showing another view while the old one draws (red when the drain returns at once); view opened under a pause; refusal and silent-core tests for the trouble case |
| 5 | yes | a change raised as a draw lands; a resume with nothing to draw (red under the two broken gates) |
| 6 | yes | gates above |

### Findings

1. **Low — the new trap's opening sentence is false for its second
   shape.** `notes-list.md`, "The drain is freed in the same step as
   its last check": "both show as a list that misses a change until
   the next one arrives". The `??=` bullet below it says the gate
   "stays busy for good", and it does: under that mutation every later
   change is dropped, not only one (five tests red, three of them older
   pause tests, e.g. `two pauses stay quiet until both have resumed`:
   Expected 5, Actual 3). The plan's Risks named it "a list that stops
   updating". One sentence to fix.

### Notes, not findings

- A. Veto row 3 holds, and it is wider than the criterion 3 text reads:
  an `open()` after the first `OpenView` has answered but before the
  draw lands returns at once, with nothing drawn and its sort and
  filter dropped. No caller reaches it (`_start` opens once;
  `showAnother` clears the id first). The `_opening` doc comment says
  "in flight" ends at the `OpenView` answer, so the code documents the
  line it draws.
- Boundaries kept: the diff touches only `open_notes_view.dart`, its
  test and `notes-list.md`; `_recoverFrom`, `_spliced`, `showAnother`,
  the pause methods, `notes_list_screen.dart`, `trash_actions.dart`,
  `test/support/` and `pubspec` are unchanged.
- No history narration in the added lines; added Dart lines are within
  80 columns; commit body within 76.
- 2026-10-10 lead: review round 1 at 1bb48220, exit back, 1 finding (low: the new trap's opening sentence says both shapes miss one change, while the ??= shape drops every later change). No RFC. The reviewer ran the gates, five mutations and five probes of its own in its worktree.
- 2026-10-10 executor: finding 1 fixed. The trap now opens with "The first shows as a list that misses a change until the next one arrives; the second as a list that stops updating for good." The plan's Risks already keep the two outcomes apart, so the plan is unchanged. Rebased onto main `a97739c6` with no conflict and folded the fix into the one commit, new tip `4e846639`. Gates: format 0 changed, analyze no issues, test +2162 all passed.
- 2026-10-10 reviewer, review round 2 at `4e846639`: finding 1 is closed. `git diff 1bb48220 4e846639 -- mobile/doc/architecture/notes-list.md` shows only the trap's opening sentence changed, and it now names the two outcomes apart. I re-ran `fvm flutter test` after the rebase: +2162, all passed. Exit: accept.
- 2026-10-10 lead: review round 2 at 4e846639 (rebased onto a97739c6, no conflict, suite run again), exit accept, 0 findings. No RFC.
