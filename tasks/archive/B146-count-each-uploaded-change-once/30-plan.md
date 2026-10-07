# B146 — plan

Prepared 2026-10-07 against `main` at 80e25787, under a lead; the
maintainer was away.

## Recommendation: cancel

No path at 80e25787 retires a row between a push's send and its ack
(`10-description.md`, "Found at 80e25787"). The engine refuses a
second record pass, and that refusal is tested; it is also what
guards the three other failures a second pass would cause, which this
task does not touch. What follows is the shape only if the maintainer
keeps the task as hardening.

## Open to veto (only if kept)

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | `apply::retire` returns whether its `DELETE` removed a row (`store::delete_outbox_row` answers the changed-row count as a bool); when it removed none, the record is not touched. | One place covers both callers (`push.rs` `record_ack`, `apply.rs` `apply_pulled`), and the second retire is the one that finds no row. It also answers the description's second question: a retire that finds no row writes no `delivered_version`, so it cannot move it backwards. | Re-read each acked row inside `record_ack`'s transaction and skip what is gone: covers the ack only. |
| V2 | The test is a unit test in `apply.rs`'s test module: the same outbox row retired twice moves `deltas_bytes` by its size once and `delivered_version` once. AC1's "through the pull's path, then `record_ack`" becomes this, and the result says why. | No contract path can retire twice: the engine refuses the second pass that would. A test that bypasses the refusal tests a state the engine forbids. | Drive two passes with the refusal patched out: tests a forbidden state through a test seam. |
| V3 | The trap in `core/doc/architecture/sync.md` ("One record pass is in flight…") drops the sentence about a delta counted twice; the other three failures stay. | Keep docs true. | Leave it: the trap would name a fault that no longer exists. |

## Analysis

```yaml
apply.rs retire (593-613): delete_outbox_row, then record.delivered_version
  = row.exported_version and, for a delta, deltas_bytes += envelope size;
  a checkpoint resets deltas_bytes and sets compact_due for a note
store.rs delete_outbox_row (630-639): DELETE by client_change_id; the
  changed-row count is dropped
push.rs record_ack (250-290): retire(db, row) for every queued row the
  ack names; queued was read before the network wait
apply.rs apply_pulled (137-141): retire only when outbox_row(id) is Some
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/store.rs:  delete_outbox_row answers bool
core/crates/keepclone-sync/src/apply.rs:  retire skips the record when
  nothing was deleted; its doc comment says so; the unit test
core/crates/keepclone-sync/src/seal.rs:   callers ignore the bool (no
  behaviour change)
core/doc/architecture/sync.md:            V3
```

## Task Checklist

1. Check the assumptions below.
2. The test (V2), red at the base.
3. V1; the doc comment on `retire` says a retire that finds no row
   counts nothing.
4. V3. Toolbox rows below.

## Boundaries

- No change to the one-pass refusal (`pass.rs` `record_start`,
  `application/record.rs`'s coalescing).
- No change to the echo rule (`own_sequences`, the contiguous ack).
- `seal.rs`'s deletes keep their behaviour: a superseded row is dropped
  without being counted, as today.
- No wire, message, backend or shell change.
- B147 and T089 do not touch `retire` or `delete_outbox_row`; no
  collision with B187, B183 or B206 (none touches these functions).

## Definition of done

Product checks:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree:

- `retire`'s only callers are `push.rs` `record_ack` and `apply.rs`
  `apply_pulled`.
- `delete_outbox_row`'s only callers are `apply.rs` and `seal.rs`.

## Risks

- A seal that drops a row the server later acks (none does today
  inside one pass) would, under V1, leave that row uncounted: fewer
  bytes counted, a checkpoint one push later. Shown by nothing today.
