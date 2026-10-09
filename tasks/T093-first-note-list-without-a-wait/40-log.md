- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. The preparer re-scoped the task (new title; sign-in, enrolment and rejoin dropped from the claim) and the lead asked for V10 (one compile-time switch: threads on native, the one-at-a-time fill in the browser build) before reading. V1 to V10 are the lead's defaults, not reviewed; the first threads a core crate starts are named for the maintainer at the accept. Lands after T092; the measurement in step 2 may make the thread design moot, reported to the lead first.
- 2026-10-09 lead (execution brief): V1 to V10 stand as written. Workers decode inside the walk, only the actor reads and writes the file; budget Start plus OpenView under 1 s at 10,000 on the host; new arm rows for Start then OpenView, the old first-OpenView row kept; `std::thread::scope`, no dependency; the executor picks the cut-over and says why; no phone; V10 as one compile-time switch on the sync crate's predicate, with a native test that threads off answers the same. Measure the split first; under half on the decode side, stop and report. The lead commits on the task branch through the executor; no `roady task` status command.

## Execution

Branch `fix/T093-first-note-list-without-a-wait`, cut from main's hash 4fcbb59f (T092's tip).

Assumptions (Definition of done), checked at 4fcbb59f:

- Every fill goes through `fill`: held. Callers are `notes`, `naming` and, after T092, `held_among`. `held_among` is what the status's count reaches over every miss (`blobs::read_apart` asks `changed_records::misses`), so after T092 it is a caller that can meet every note, as T092's plan said. `checked.rs:201` and `fork.rs:298` reach `notes`; the transfer reaches `naming` through `walked(free_unnamed)`.
- `Start` walks every note in `sweep_trash`'s writer transaction before its status walk: held (`start_and_announce` -> `empty_due_trash` -> `sweep_trash` -> `checked.notes()`; then `restate`).
- `NoteRowDecodes` is an `AtomicU64`: held (`engine.rs:194`); a `&` crosses to a scoped thread.
- `Note` is plain data: held (`model.rs:721`, Strings, maps, Vecs, Options); `DocumentError` is plain data too.
- No crate under `core/crates/` starts a thread: held. Only `bindings/flutter/src/actor.rs` does.
- T092's points: `held_among` added (a fill caller); the count is a query with misses read apart through `held_among`; step 0011 taken; a `SyncPass` row in `scale_arm`; `project` the full walk; `fill`, its savepoint and `walked` unchanged. All held.

### Step 2: the split, measured before any code

Release, host, `nproc` 12. The Start and OpenView rows are the arm's new rows (written first, so the base could be measured); the split is a probe in `fill` (timers around the row read, the decode with the document's drop, `.note()`, the JSON and the statements), never committed. The probe costs six clock reads a miss against 150 µs.

```yaml
base 4fcbb59f, load 1.4 (run 2; run 1 at load 11-13 gave 1789 / 1601 ms):
  N = 10,000      first Start (cold)   OpenView after it   together
    nothing owed  1684.6 (10000 dec.)  55.1 (0)            1740
    picture owed  1647.4 (10000)       49.4 (0)            1697
    first OpenView (cold), the old row: 1584.6 / 1556.2
  N = 1,000       154.8 / 168.3        5.0 / 6.0
the Start's fill at 10,000, nothing owed, summed over 10,000 misses (ms):
  row read 226.8, decode 882.3, Note 143.5, JSON 42.5, statements 249.3
  = 1544.5 of the Start's 1684.6; the rest (140) is the listing query,
    the sweep's loop and the restate
  decode + Note + JSON = 1068.3 = 69 % of the fill
outputs: scratchpad T093-base-scale-probe-1.txt (load 11-13),
         T093-base-scale-probe-2.txt (load 1.4)
```

69 % is above the stop rule's half: the thread design stands. What stays on the owner (read, statements, the rest) is about 616 ms, so with the decode spread over the cores the budget is reachable but not by much; the row read (a fresh `SELECT` of every column per miss) and the statements (prepared again per entry) are the owner's share to watch.

### The fill, and what the plan left to the executor

- **Cut-over: 32 misses** (V5). Below it one at a time, as before. At about 150 µs a miss on the host, 32 are 5 ms, a third of a frame; a keystroke's walk meets one or none; a thread started costs tens of µs and wakes a core the phone's UI may want.
- **Batches of 256 rows** read on the owner, then decoded. Bounds the memory (a long-history note has a large row); costs 40 rounds of thread starts at 10,000, which the figures absorb.
- **The worker path reads only the `document` column, through one prepared statement per walk**, not `store::record` (every column, prepared per call). The one-at-a-time `fill` is unchanged. The whole Start came out at 385-425 ms, under the probe's 616 ms owner's share; the split after the change was not probed. No statement caching was needed for the budget, so the writes are as they were.
- **The JSON moved to the workers** too (the plan's "if step 2 shows it worth moving": 43 ms of 1,545). `write_entry` now takes the JSON; the one-at-a-time path serialises before the savepoint instead of inside it, which writes nothing either way when it fails.
- **Errors stop where one at a time stops.** The fill returns the notes up to the first failure and that failure (`Filled`); a walk takes them in id order and meets the failure at the same note, after the same open-note reads in `naming`. A read error mid-batch is met after the misses before it are written. On failure the workers have decoded the rest of the batch, so the decode count is higher than one at a time's: the count is the same on success, which is what the criterion asks.
- **Where no worker can start** (`available_parallelism` fails or says 1) the walk fills one at a time; a worker whose spawn fails leaves its share to the owner (`spawn_scoped` returns the error rather than panicking). A worker that panics is re-raised on the owner.
- **The seam** (V10) is one predicate used twice: on `mod on_workers` and on the statement in `fill_misses` that calls it. On `wasm32-unknown-unknown` neither exists, so the threaded half is not compiled; the wasm clippy line and the wasm-pack build are the evidence.
- `engine.rs` not touched. `keystroke_over_a_session.rs`: `scale_arm` and its output, plus `cold_start`, a helper only `scale_arm` calls, beside it (the arm needs a second database for the Start rows so the old first-OpenView row stays cold). Read as within "scale_arm and its output"; the lead may judge otherwise.
- The tests cannot go red at the base: they call the new fill, and their walk-level claims (same answers as one at a time) hold at the base by construction. Each was shown to fail by a mutation of the worker path instead (`50-result.md`).
- Measurement noise: a base run at load 5-13 gave a first sync at 10,000 of 22.4 s (longest step 1.8 s) against 7.9 s at load 6-9 a minute later; the figures in the result are the lower-load runs, each beside its load.
- `application_index.rs` gained one test (the plan allowed it): the claim "after Start over an emptied index, OpenView decodes no row and answers the full index's cards" is only visible through the application.
