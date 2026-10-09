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

## Review round 1

2026-10-09, reviewer (fresh context), own worktree detached at 2c5ee42b, base 4fcbb59f. Exit: **accept**, one low finding and two nits. Outputs in the session scratchpad, prefixed `T093-review-`.

```yaml
gate (tip):
  cargo fmt --check:                  clean
  cargo clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast:          1608 passed, 0 failed, 57 ignored
  wasm-pack build bindings/wasm --release --target web: built
  check.mjs --browser chromium:       passed: true
  cairn arch check / adr check:       no findings / no findings
  the three awk lines:                each printed nothing
  repeated 20 times:                  application_index's new test (random ids) 20/20;
                                      note_index's unit tests (threads) 20/20
one writer (read line by line):
  workers get a Decoder (peer, &NoteRowDecodes, a bool) and &[Vec<u8>];
  no Storage, Connection, Statement or transaction reaches them. The
  DOCUMENT statement, every read and every write_entry_if_it_fits run on
  the owner, in id order, after thread::scope has joined every worker.
panic (probe, not committed): a worker asserting on one row of 300
  misses (the second batch): the panic is re-raised on the owner
  (resume_unwind), the scope joins the rest, and the walk's transaction
  is rolled back by its drop on unwind, so the 256 entries of batch 1
  are gone: 298 decodes, index empty after. The savepoint plays no part;
  the outcome is the base's for a panic on the owner.
V10 (probe): compile_error! inside mod on_workers and a wasm-only one in
  one_by_one, cargo check --target wasm32-unknown-unknown -p
  keepclone-wasm: only the one_by_one probe fires.
mutations (run here, each restored; sync and core packages):
  shares joined in reverse:       6 red (5 note_index, the application test)
  no entry on the worker path:    4 red (3 note_index, the application test)
  Decoder entries always true:    1 red (a_full_file_answers_many_misses...)
  undecodable row skipped:        1 red (a_row_that_does_not_decode...)
  worker path without savepoint:  1 red (a_refused_fill_over_many_misses...)
  naming's open check dropped:    9 red (2 note_index, 7 application/sync)
  at the base: the new note_index tests do not compile (they call the new
  fill); the application test passes there (a behaviour guard).
timing, release, what_a_view_costs_at_scale, 10,000, together
(Start + OpenView after; nothing owed / picture owed):
  base, load 6.3-5.6:   1588 / 1586 ms   old cold OpenView 1561 / 1551
  tip,  load 5.1-4.5:    443 /  494 ms   old cold OpenView  594 /  408
  tip,  load 8.4-8.0:    497 /  458 ms   old cold OpenView  377 /  381
  tip,  load 3.5-3.3:    534 /  468 ms   old cold OpenView  390 /  417
  tip,  load 9.6-10.7:  1080 /  516 ms   (B099 running; load, discarded)
  split probe on the base, Start at 10,000, load 9.5-8.9: read 239,
  decode 946, Note 154, JSON 41, statements 240 = 1620 ms; decode + Note
  + JSON 70 % (the executor's 69 %).
findings:
  - low: engine.rs:191-192 says NoteRowDecodes is atomic "only so a &
    reaches it ...; nothing races". Worker threads now increment it at
    once (note_index.rs:571); the comment is false. engine.rs was out of
    bounds (T087); a one-line fix when that allows.
  - nit: application-api.md's cost table says "median of 5", but the two
    new rows, like the old first-OpenView row, are one sample each
    (cold_start, cell(&[started])).
  - nit: the predicate twice (note_index.rs:428, :450) is one switch in
    effect: a drift breaks the wasm build or leaves dead code that falls
    back anyway (available_parallelism errs on wasm32-unknown-unknown).
not run: the S23 (V6, optional); what_a_command_waits_behind_a_record_pass.
```
- 2026-10-09 lead: review round 1, exit accept with 1 low finding (the NoteRowDecodes comment in engine.rs says nothing races; the workers now increment it) and 2 nits (the cost table's "median of 5" over one-sample rows; the cfg predicate written twice). The lead sends it back for the comment and the table note, with a rebase onto 2c8dc2aa (T101; no shared file). Named for the maintainer at the accept: the first threads a core crate starts (note_index.rs fill_misses to the end of mod on_workers; storage.md's new paragraph); ADR-0038 unchanged because the workers never touch the file.

### Answers to review round 1

Rebased onto 2c8dc2aa without conflict; the branch is now 5c82914a (fix, `Closes T093`), 7edcfa2a (test), 8c98f470 (doc), 12d4cd62 (doc, the answers below). Tip 12d4cd62936cf9507a9e99c91c0d658ead2e37ab.

- **Low, the counter's comment: changed.** `engine.rs` is touched for this one comment, which is why the Boundaries allow it: the change in `note_index.rs` made the comment on `NoteRowDecodes` false, and the comment belongs to the type. It now says the counter is atomic because a walk filling many entries counts there from several worker threads at once, and that a `&` also reaches it from inside a transaction. No code change; `Relaxed` stays right, since the count is read only after the scope has joined every worker.
- **Nit, the cost table: changed.** The note now says each range covers two runs, and both the nothing-owed and picture-owed cases. Status, SetPinned, Edit and SyncPass are each a median of 5 per run. The first Start, the OpenView after it, and the first and second OpenView are one sample per run.
- **Nit, the predicate written twice: left as it is.** It cannot be one attribute without compiling the threaded half for the browser. One `cfg` on the module, with a call the browser build also compiles, needs one of these:
  - an `on_workers` that exists on wasm too. Its `thread::scope` code would then be compiled for `wasm32-unknown-unknown`, which V10 rules out ("the threaded code never exists in the wasm build").
  - a second, browser-only `on_workers` that falls back. That is the same predicate written twice again, negated.

  The two spellings sit eight lines apart and name the same predicate. If they drift, either the wasm build breaks or dead code is left that falls back anyway, as the reviewer says. The wasm clippy line and the wasm-pack build in the gate catch the first case.
- Gate on 12d4cd62: below and in `50-result.md`. The release rows were not run again; the fill is unchanged since 2c5ee42b.

## Review round 2

2026-10-09, reviewer, same worktree detached at 12d4cd62. Exit: **accept**, no finding.

```yaml
range-diff 4fcbb59f..2c5ee42b 2c8dc2aa..8c98f470: all three "=" (unchanged)
12d4cd62: engine.rs:191-194 (comment only) and application-api.md:766-769
  (the table note); nothing else
the comment: true; the workers add to the counter at once, and the
  count is read after the scope joins them
the table note: matches the arm; keystroke_over_a_session.rs:1013-1016
  print the four rows above Status from one sample each (cell(&[...])),
  and Status, SetPinned, Edit and SyncPass from five
predicate written twice: the reason holds. One cfg would compile the
  threaded half for wasm or need a negated copy of the same predicate.
  Closed as a nit, not a finding.
gate run here on 12d4cd62:
  cargo fmt --check: clean; clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast: 1610 passed, 0 failed, 57 ignored
  cairn arch check / adr check: no findings / no findings
  the three awk lines: each printed nothing
not run: release rows, wasm build, browser check (no .rs change to
  the fill since round 1, where they passed here)
```
- 2026-10-09 lead: review round 2, exit accept, 0 findings. Tip 12d4cd62 on 2c8dc2aa (current main); the executor and the reviewer each ran the gate on the tip (1610 passed, 0 failed, 57 ignored; wasm build and browser check passed on the executor's run).
