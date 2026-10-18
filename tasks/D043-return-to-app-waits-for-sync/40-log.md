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
