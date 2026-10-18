# Make the live test of a label deleted for good pass: its offline flush now sends nothing and answers Completed

# Abstract

The live test `a_label_deleted_for_good_leaves_no_copy_of_its_name`
fails on main. The phone's exit flush, pointed at an unreachable
address, answers `Completed` where the test expects `Unreachable`. The
likely cause is B235's hold on cutting writes: the test is stale, the
engine does what its docs say. A developer who runs the live suites by
hand sees one red test out of 37 and cannot tell which it is.

# Context

Seen by F156's executor and confirmed by its reviewer, on 894df817,
against a freshly built backend stack of their own (the reviewer's had
`keepclone.sync.maintenance-cron` every 2 s). The other 36 live tests
pass. The failure is the same at 04eee9fc, so it predates B239 and
F156. No gate runs the live suites, so nothing caught it.

The failing assertion,
`core/crates/keepclone-core/tests/live_convergence.rs:497`:

```rust
let mut offline = phone_device.open_on_at(&phone_clock, UNREACHABLE_URL);
assert!(offline.rename_label(&spare, "Guest").unwrap());
phone_clock.advance(CADENCE);
assert_eq!(
    offline.flush_on_exit().await.unwrap(),
    PassOutcome::Unreachable      // got: Completed
);
```

The test was written in 743d2999 (B037). B235's review round 1,
cda3d3fc on 2026-10-18, changed the exit flush and did not touch this
file. B235's result says the optional live run was not made.

What the code does now, read at 894df817 and not probed:

```yaml
rename_label:
  a label rename cuts the labels record: it is marked cut_due (B235)
flush_on_exit (keepclone-sync/src/pass.rs, record_start):
  the phone pulled one CADENCE earlier, so pulled_recently() is true
  -> seal_gate_and_push with Checkpoints::Forbidden, no pull
seal (keepclone-sync/src/seal.rs, module doc):
  "an exit flush seals nothing of such a record: it stays owing,
  cut_due, for the next pass"
push (keepclone-sync/src/push.rs, send_queued):
  the outbox is empty -> push_done
push_done (pass.rs:635):
  not a Sync pass -> Ended(Completed), without any request
```

So the unreachable address is never asked. Before cda3d3fc the rename
was sealed as a delta and pushed, the push met the unreachable address,
and the flush answered `Unreachable`, as the test expects.

The docs describe the new behaviour:

- `doc/architecture/history.md`, "An exit flush that has not pulled
  sends no cut, and no cutting write as a delta either".
- `doc/architecture/sync-loop.md`, the exit flush table: "a record owing
  a cut is held back, still owing, for the next pass".
- `core/doc/architecture/sync.md`, trap "A checkpoint is sealed only in
  a sync that pulled".
- `core/crates/keepclone-core/src/application/sync.rs`, `record_pass`:
  "A flush skips its pull when one drained recently, and with nothing
  to send it then completes without a request". The shell records no
  ending for such a flush, so the phone is not shown as synced.
- ADR-0040 r14 and ADR-0018 "The labels record" (both revised on
  2026-10-18) say a cutting write waits for a pass that pulls.

## The two readings

**A. The test is stale (more likely).** It was written when a rename
went out as a delta. B235 decided, on purpose and in the records, that
an exit flush without a pull holds a cut back. With nothing else owed,
the flush asks the server nothing, and `Completed` is its documented
answer. The test's point still holds: the rename is never pushed, and
the later rebuild on the laptop's cut is what keeps it.

**B. The engine answers wrongly.** An exit flush that leaves an edit
owing and asks no server still says `Completed`. A caller could read
that as "everything went out". Against this reading: the code says
this on purpose, and `record_pass` in the application layer already
ignores a `Completed` that reached no server. Nothing in the ADRs says
the flush must report a held edit.

This is filed as T on reading A. If B holds, it becomes a bug and its
proposed home is v2.1 ("harden what is built", tests that say what the
code does). The placement is the maintainer's.

## What decides between them

- After the flush, read the phone's store: the labels record still
  owing and `cut_due`, no outbox row for it. Then the hold is what
  emptied the push (A).
- `last_pass_moved()` after the flush: `sent == 0` and
  `drained == false` show no request was made (A).
- The same flush with an edit that does not cut, such as a note edit,
  must answer `Unreachable`. If it does not, the flush's error path is
  broken (B).
- Run the test with line 497 changed and see whether the assertions
  after it pass: the label purged on both devices, "Guest" on both,
  "Taxes" and "Spare" in no server row and in no device's store. A
  failure there is a separate engine bug, filed on its own.

# Open questions

- Do the assertions after line 497 pass once it is changed? Not known:
  the test stops at 497. Since B235 the phone's rename reaches the
  server as its own cut on the next pass, not as a delta. That pass
  pulls the laptop's cut first, so the rename is kept from the history
  before the cut (B239's fix, 894df817).
- What should the flush line assert? Options: `Completed` alone; or
  `Completed` plus "nothing sent" and "the labels record still owes a
  cut", which pins B235's hold in the live suite too. The second says
  why the address is never asked.

# Goal

The live test says what the engine does after B235: the offline exit
flush holds the rename back and sends nothing, and the test passes
against a stack of one's own.

# Acceptance Criteria

1. `a_label_deleted_for_good_leaves_no_copy_of_its_name` passes against
   a freshly built backend stack of one's own, with the toolbox's live
   line.
2. The flush line asserts what the engine does after B235, and its
   comment says why the unreachable address is never asked.
3. The assertions after line 497 are unchanged, or any change is named
   with its reason. A failure there that is the engine's is filed as
   its own task.
4. The other 36 live tests still pass in the same run.

# Evidence

Reproduce on a stack of one's own (`backend/README.md`; the shared
`docker compose` stack on `:8080` belongs to every worktree):

```sh
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core \
  --test live_convergence -- --ignored \
  a_label_deleted_for_good_leaves_no_copy_of_its_name
```

The full live line is in `doc/toolbox.md`. Seen on 894df817 and
04eee9fc: `left: Completed`, `right: Unreachable` at
`live_convergence.rs:497`.

Related: B235 (the hold, cda3d3fc), B239 (the rebuild that keeps a
device's own change), B037 (the test's origin).
