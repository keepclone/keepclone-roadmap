# Result

## Commit

```
fix(sync): give the seeding pass a key it can always resume from

Seeding paged devices by enrolment time and resumed from the last
one it saw. `created_at` is not unique, so a full page whose rows
all shared one instant left the pass with no legal move: resuming
from that instant re-reads the same page, resuming after it steps
over rows never seen. It returned -- and every later pass returned
in the same place, so the tail of that page was never seeded at
all. The comment promised the next pass would retry, and nothing
about the input changes between passes.

The key is now the pair `(created_at, device_row_id)`, which is
unique, so there is always a next row and the loop always advances.
The stall branch and its warning are gone. `enrolledSince` grows a
nullable resume id rather than gaining a sibling method, so
ADR-0025's port table keeps its length; null still means the first
page, which is the inclusive lower bound the overlap window needs.

Unreachable in practice -- it takes 501 enrolments inside one
microsecond -- and since U003 it cost liveness rather than data,
because collection confirms an empty cursor set against auth/
before dropping anything. Fixed because the branch was wrong by
construction, not because it had bitten.

Closes B019
```

## Summary

`DeviceCursorReconciler.seedMissingCursors` could reach a state it could not
leave. It paged `enrolledSince(since, batchSize)` and set `since` to the last
row's `created_at`; when a whole page shared one instant, `since` did not
move, and the code detected that and returned rather than looping. Every
later pass recomputed the same `since` from the same watermark and stopped at
the same row, so the devices past it never got a cursor — on any pass.

The fix is the keyset the sibling sweep already used: resume by
`(created_at, device_row_id)`. Ids are unique, so the loop always has a next
row and the stall branch is deleted rather than documented.

Where to look: `DeviceCursorReconciler.seedMissingCursors` for the loop, and
`DeviceCursorSeedingTieTest` for the tie driven through it.

## Changes

| File | What it now does |
| --- | --- |
| `backend/.../auth/DeviceRepository.kt` | the delta scan orders by `(created_at, id)`; a declared `findAllEnrolledAfter` resumes strictly after one row of it. Declared and not derived because Spring Data has no method-name form for a row comparison |
| `backend/.../auth/DeviceDirectory.kt` | `enrolledSince` takes a nullable `afterDeviceRowId` and picks the query; the docstring says why the key is a pair and that only the *tie* is exclusive, never the window |
| `backend/.../sync/DeviceCursorReconciler.kt` | carries the resume id beside the instant; the `oldestUnseen == since` branch, its `logger.warn` and the now-unused `logger` field are gone |
| `backend/.../sync/DeviceCursorSeedingTieTest.kt` | new: five devices at one instant, batch size two, driven through `seedMissingCursors()` |
| `backend/.../sync/SyncService.kt` | KDoc only — it cited the stall as a reason the collect-side fail-safe matters; now cites the reason that survives |
| `backend/.../sync/TombstoneCollectionTest.kt` | comments only — two cited the stall. The tests are unchanged |
| `doc/adr/0025-...md` | the `enrolledSince` port row changes shape; Revisions entry for 2026-08-20 and `revised:` extended |
| `backend/doc/architecture/tombstone-collection.md` | the stall trap is replaced by "A resumable pass has to page on a unique key"; the two-source bullet names the reason that survives |

## Tests

```sh
cd backend && ./gradlew test          # BUILD SUCCESSFUL -- 110 cases, 0 failures
cairn adr check                       # no findings
cairn arch check                      # no findings
grep -rn "seeding stall" backend/ doc/   # nothing
git status --porcelain frontend/ backend/src/main/resources/db/migration/   # empty
```

Two new cases in `DeviceCursorSeedingTieTest`, both driven through
`reconciler.seedMissingCursors()`:

- **every device sharing one enrolment instant is seeded** — five devices
  stamped at one instant, batch size two, all five hold a cursor afterwards.
- **a tied instant no longer stops the pass short** — the watermark moves off
  the tie, which only a pass that reached a short page writes.

Both were run against the loop restored to its old shape, and both failed.
The five-device count and the far-future instant are what make that
deterministic rather than lucky; `40-log.md` records why, because the obvious
three-device version of this test passes against the bug.

Checked by hand: nothing. No HTTP surface — the pass is scheduled — so no
`backend/tool/smoke_test.py` check, per the plan's boundary.

## Documentation

Updated: ADR-0025, `backend/doc/architecture/tombstone-collection.md`, and
the two KDoc/comment sites that named the stall.

The trap section is **replaced, not deleted**. The stall itself stopped being
true, and `doc/architecture/traps/schema.yml` says such a trap is deleted —
but the fact underneath it did not stop being true and is the thing that
would be got wrong again: a resumable pass has to page on a unique key. So
the heading now states that claim, binds the same code, and the stall is the
worked example inside it.

Deliberately left alone:

- **`TombstoneCollectionTest`'s "a device the seeding step cannot reach still
  holds a tombstone".** A plan boundary, and it holds: the test manufactures
  its state with `deviceCursors.forget(...)` and an aged `created_at`, which
  this task does not make unreachable. A device older than the seed window is
  still one seeding will not reach. Only its comments changed.
- **ADR-0013's 2026-08-19 entry**, which cites the stall as an example of why
  the collect-side fail-safe matters. Dated entries record what was thought
  then; its argument survives on its other example, and that example is now
  the one `tombstone-collection.md` carries, so the reference still lands
  somewhere that explains it.
- **`seed`'s `insert ... on conflict do nothing`.** A boundary, and the
  overlap window depends on re-seeding being free.

## Follow-up

- **`forgetRevokedDevices` pages by id alone and is correct**, but nothing in
  the code says *why* that is safe where the other half was not. The new trap
  section is where a reader would look and it now says it. No task.
- **The done gate learned something.** Its two greps looked for the exact
  strings the log message and the trap heading used, and the `SyncService`
  KDoc said it a third way and matched neither. The gate now greps the stem.
  Worth carrying to other tasks that gate on a phrase rather than a command.
