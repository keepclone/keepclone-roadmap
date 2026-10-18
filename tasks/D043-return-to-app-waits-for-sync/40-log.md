- 2026-10-18 lead: prepared under a lead; ready, no signal. Docs only; executor in its own worktree from 488d77c4.

## Execution, 2026-10-18

Branch `doc/D043-returning-waits-for-a-running-sync`, cut from
`488d77c4`; tip `4975b90dc0787169d858a544283eec6ded79e19b`.

Assumptions, checked against the tree at `488d77c4`:

- `passNow` and `syncNow` are one-line calls of `_askedFor`: held
  (`sync_clock.dart:158` and `:165`).
- `_moved` is the only caller of `passNow`, and nothing follows its
  await but a catch: held (`grep passNow mobile/lib` finds one call,
  `sync_running.dart:140`; lines 139-143 are the try and an empty
  catch).
- The only one-reader claims are `sync.md` 70-71 and
  `application-api.md` 1523-1526: held. The step-5 grep found two more
  lines naming "Sync now" with the flag, both left: 246-247 is veto row
  5, and 253-255 is about `SyncNow`'s storage read, which is the
  button's alone.
- `B235` does not edit these passages: held (its plan names
  `application-api.md:2495` only).
- `00-meta.yml` already listed `core` in `components`; no edit needed.

Line numbers matched the plan.

One new source line in `application-api.md` passed 80 characters after
the reflow; broken in two. The line after it was already longer than
80 at the base and was left alone (outside the passage).

## Review, 2026-10-18

Tip `4975b90dc0787169d858a544283eec6ded79e19b`, base `488d77c4`
(`git merge-base main HEAD`). Exit: **accept**.

Each changed sentence, checked against the code at the tip:

- `sync.md:70-71`, both wait on the flag: true. The only reader of
  `passInFlight` in `mobile/lib` is `SyncClock._armOnce`
  (`sync_clock.dart:224-225`); the waiters it releases are parked by
  `_askedFor` (`:179-182`), which both `passNow` (`:158`) and
  `syncNow` (`:165`) call.
- `sync.md:216-224`, one method, through the guard, released after
  the surfaces read the status: true (`_askedFor` waits on `_busy`,
  sends through `_work`; `_armOnce` runs `afterWorking` before
  `_passIsOver`). The read on `StatusChanged` is
  `SyncRunning._followed` (`sync_running.dart:92-94`).
- Coalesced, no `PassFinished` of its own, for both: true.
  `record.rs:98-99` answers `Accepted` with no events while
  `sync.record` is set; `sync_now` (`:126-134`) ends in `sync_pass`.
- `sync.md:224-226`, nothing acts on the front's end: true
  (`sync_running.dart:139-143`, an empty catch, nothing after).
- `sync.md:226-228`, the storage read is the tap's: true
  (`record.rs:110-117`); the spinner hangs on it
  (`sync_screen.dart:385`).
- `application-api.md:1523-1526`, a "Sync now" or a return to the
  front: true; the same page says the shell sends `SyncPass` after
  `Lifecycle(Foreground)` (`:270-272`).

Boundaries: `git diff --stat 488d77c4` names the two pages only; no
heading or `trap:` line in the hunks; no ADR or code path. Veto rows
1-5 held as written. No history narration in the added lines ("now"
appears only in "Sync now").

Checks run: `cairn adr check` no findings; `cairn arch check` no
findings; `cairn context mobile/lib/sync/sync_clock.dart` still lists
"The schedule is instants, not a period". The result's greps can
fail: all three old sentences are found at `488d77c4`
(`git grep` on the base) and none at the tip.

Noticed: `application-api.md:1529-1530` "showing the button busy"
still names only the tap's button in a passage that now covers the
front too; true, since the front has no button.
- 2026-10-18 lead: review round 1 at 4975b90d, exit accept, 0 findings, reviewer ran its own checks. main is still 488d77c4, no rebase needed.
