# Plan: T055

The description's Context says what runs where on main at b2bd3f89 and
where the old figures came from. Read it first.

## Open to veto

Defaults taken while preparing under a lead. Each is open to veto.

| # | Default | Rejected alternative |
| --- | --- | --- |
| 1 | No second connection and no second thread | A read connection inside `keepclone-storage`: an `Edit` is a write, the one thread still waits for the step, ADR-0038 rejects a thread with its own connection, and the browser refuses a second one |
| 2 | The checkpoint stays `TRUNCATE`, at the end of the record pass's last step | `PASSIVE`: leaves freed page images in the log (`storage.md`). A step of its own: only reorders the inbox. Less often: widens ADR-0016's power-cut window |
| 3 | The log's restart stays with the next write, and is recorded with its reason | A write inside the pass right after the checkpoint: moves the ~4 ms into the step, where a keystroke arriving then waits for it anyway |
| 4 | Measure first, on today's code, by extending the existing ignored arms | Decide on the old figures: B117's predate F151, and "a third of a second" was never measured |
| 5 | The bar: a piece whose own delay to a keystroke's answer is 50 ms or more (host, release, on a file, median) gets a code change; under it, docs only | One frame (16 ms): no frame waits for the core (`editor.md`). B117's 2x ratio: against a 1 ms keystroke it flags 4 ms nobody sees. 50 ms is half of the 100 ms at which an answer stops reading as immediate, for a phone slower than the host |
| 6 | Checkpoint or restart at or over the bar: stop, record the figures in `40-log.md`, report to the lead; no code in this task | Pick one of row 2's shapes now: each changes how a pass ends or ADR-0016's window, and the old figures (≤ 21 ms) say it will not be needed |
| 7 | Picture sizes: 3 MiB (a phone camera JPEG; the core keeps originals, `keepclone-core/src/image.rs`) and the cap (`CAP_BYTES`), one and four pictures each | The cap only: overstates the common case |
| 8 | No message, `api.rs`, actor or engine change | — |

## Signal S1: the re-seal over the bar

Expected from the old figure, if the cost is linear in bytes: four
3 MiB photos about 100 ms, four at the cap about 350 ms. Both are over
the bar, so the measurement will likely put this in front of the lead.
There is no obvious default:

```yaml
a: record the figures in attachments.md and file a task for (b);
   no code here                                       <- recommended
b: split the re-seal across steps in this task: each picture sealed in
   a step of its own before the page applies. Changes the pass's
   steps (pass.rs) and gives up the fork's one transaction (ADR-0014
   §4, ADR-0038 "every guarantee stands on one transaction"), in
   fork.rs, where F124 and B212 work
c: record the figures and accept them; no task
```

Why (a): a fork happens to a device back after the horizon or to a
note deleted for good elsewhere while it owed an edit, so it is rare;
the field does not wait for the answer; and (b) is a change to the
sync engine's shape, which deserves its own preparation. The plan
below is written for (a). If the lead picks (b), this plan is prepared
again.

## Phase 1: measure

Run each with its `doc/toolbox.md` row, release, `--test-threads=1`,
with `uptime` noted. Record every figure, the commit and the load in
`40-log.md`.

- **The tick** (`keepclone-core/tests/keystroke_over_a_session.rs`):
  extend the tick arms so a record pass's steps are timed one by one
  (`timed_record_steps`, :1191, does this for another arm), at N = 1,
  20 and 100 on a file and N = 20 in memory. Per tick: the step that
  ends the pass, the longest step, the first `Edit` after the tick, a
  steady `Edit`. The figures must show:
  - the checkpoint's own share of the ending step, separate from the
    rest of that step's work;
  - the restart's own share of the first `Edit`.
- **The fork** (`keepclone-sync/tests/attachments.rs:2353`, the
  existing ignored arm): one and four shared pictures, at 3 MiB and at
  the cap. The figures must show the re-seal's own share of the step
  that applies the forking page, separate from the fork's other work.
- Apply the bar (row 5) to each piece's own share. Write the decision
  per piece in `40-log.md`.

## Phase 2: docs

- `core/doc/architecture/storage.md` :148-164: what a keystroke waits
  on (the step on the core's thread, since F151); the checkpoint's and
  the restart's figures from Phase 1; why the restart stays (row 3);
  no second connection, citing ADR-0038 in place of the claim that one
  would fix it.
- `core/doc/architecture/attachments.md` :1086-1110: the Phase 1
  figures in place of the 10 MiB-only table and the worked-out third of
  a second; the fix paragraph says what does free the thread (a split
  across steps) and why neither a second connection nor a
  prepare-then-write inside one step does.
- `doc/toolbox.md`: the `attachments` row and the
  `keystroke_over_a_session` row describe the extended arms.
- `core/doc/architecture/sync.md`, "A pass ends by emptying the
  write-ahead log": change only what Phase 1 makes false.

## Files

```yaml
core/crates/keepclone-core/tests/keystroke_over_a_session.rs: the tick
  arms (also edited by T053 in progress and T085 ready)
core/crates/keepclone-sync/tests/attachments.rs: the fork arm
core/doc/architecture/storage.md: (also T085, T054)
core/doc/architecture/attachments.md
doc/toolbox.md: two rows
```

## Boundaries

- No change to `keepclone-storage/src`, `pass.rs`, `fork.rs`,
  `apply.rs`, `actor.rs` or the wasm binding: the decision is by
  number, and over the bar the task stops (row 6, S1).
- No change to `Command`, `Reply`, `CoreEvent` (`messages.rs`),
  `api.rs` or `frb_generated.rs`: F124 is changing messages now.
- No ADR edit: ADR-0016 and ADR-0038 stand as written.
- Commit no scaffolding (a checkpoint switched off, a probe) and no
  measurement output.
- The new figures print; none is asserted against a wall clock.

## Definition of done

Product checks: `cd core && cargo fmt --check`,
`cargo clippy --all-targets -- -D warnings`, `cargo test`; the two
measurement rows in `doc/toolbox.md` for the figures.

Assumptions about the tree, to check before the first edit:

- `Storage::checkpoint` is called in `src` only by `pass.rs:403`
  (`empty_the_log`), `Storage::close` (`lib.rs:183`) and the two
  wrappers (`keepclone-core/src/storage.rs:57`,
  `bindings/wasm/src/lib.rs:190`).
- `empty_the_log` runs only from `after_record_step` (`pass.rs:311`),
  inside the step that ends a record pass.
- `reseal_shared_pictures` is reached only from `keep_as_copy`
  (`fork.rs:185`), from `apply.rs:272` and `:425`.
- `a_laptop_behind_the_horizon` (`attachments.rs:2013`) shares one
  picture of the size it is given.
- The actor serves one envelope at a time (`actor.rs:383-430`).

## Risks

- The host is shared: a cell moves ±30%. The checkpoint's old figures
  sit far under the bar, so load does not flip that decision; the
  re-seal at four 3 MiB photos may sit near it. Run that cell again at
  a lower load before deciding.
- In-memory and on-file arms differ in more than the log; a share
  taken as their difference can carry other I/O. That is why the
  shares are named as claims above.
- The test pictures are constant bytes. Sealing does not compress, so
  the cost should not depend on content; a figure far from linear in
  size says otherwise.
