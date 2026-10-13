# Log: T096

Executed under a lead, maintainer away. Branch
`test/T096-smooth-typing-while-offline-edits-go-out`, cut from
`c5a6880a`, rebased onto `d7080225` at the end.

## Plan assumptions, checked at c5a6880a

```yaml
refetched is the one place a sync seals; seal_gate_and_push and
pull_stopped are the exit flush's only seals:
  held. Line numbers moved by about 6 since 0119513b (refetched 426-440,
  push_done 444-453); engine.rs owes_edits also reads records_owing,
  but only to answer whether anything is owed
push_done is the one place a pass compacts:            held
RecordStep is matched only in pass.rs, account.rs, record_steps.rs,
deletes.rs, attachments.rs:
  broken, harmlessly: rejoin.rs:704 reads it with a let-else, which
  compiles and panics only if a Continue came before the push; its
  arrangement owes too few records for that, so it is left alone
the actor spawns every call and posts its answer behind queued
envelopes, reading no field of Call or Arrival:        held (actor.rs
  426-500)
no command pulls or moves the cursor between two pieces: held
an edit to a sealed note sets due_at and leaves exported_version:
  held (merge_edit sets due_at; only seal_as writes exported_version)
the bridge's pass seals all 500 notes:                 held (each closed)
```

## The measurement's arrangement changed

The new row first copied one note's row 480 times, as the other scale
rows do. A copy is written beside the note index, so the first status
after it decoded all 480 (the first step read 19 ms); a `Start` before
the pass fills the index, as the app's launch does. Later the row
gained an in-memory arm, which cannot share a file with a second
connection, so both arms now build every note through the account.
The base figure (542 ms whole, 305 ms longest) was taken with the
copies; application-api.md says so. A second base run with the new
arrangement was refused by the session's permission check (checking
the base sources out over the committed branch), so it was not taken.

## V11: the ack and the gate were over the bound

Measured at 500 notes on the first pieced build: the ack's own work
45-50 ms, the gate 8 ms and the request 4 ms. The cause was reads, not
the batch: `retire` read every record whole and wrote it back through
`save_record` with its document, the gate read every outbox row with
its envelope and every record whole for one column, and the loops
prepared each statement afresh. Fixed inside their transactions: a
column-only read and update for `retire` (same values written), an
outbox read of holds alone and a `newest_min_write` read for the gate,
cached statements on the ack's and the gate's loops. After: ack 5 ms,
gate 0.8 ms, request 2 ms; the step sending the push 7.6 ms and the
ack's step 11 ms in memory.

## What is still over a frame: SQLite's write-ahead log

With the seal and compaction pieced, every step's own work is under a
frame in memory (longest 11 ms at 500 notes, load 2.5). On a file the
longest steps are 20-35 ms. A probe on `Storage::transaction`'s commit
showed why: a commit that crosses SQLite's 1,000-page automatic
checkpoint takes 15-30 ms on this host, and the pass's own last step
(`wal_checkpoint(TRUNCATE)`) 9-32 ms. A pass writing 500 notes crosses
the mark two or three times. Tried as an experiment and reverted:
`wal_autocheckpoint = 100` did not bring the file figures under the
bound (longest 34-50 ms, at load 3-6). Not decided here: it is a
storage change reaching every write. Reported to the lead as a
signal.

## Rebase

Rebased onto `d7080225` (F152 and T097 on top of c5a6880a). One
conflict, `doc/toolbox.md`: F152 added the passphrase row at the same
place as this task's owed-push row; both kept. `calls.rs`,
`keystroke_over_a_session.rs`, `application-api.md` and `bindings.md`
merged on their own. The task's two commits were folded into one.
The Definition of done ran again in full after the rebase.

## The lead's decision on the signal

The bound covers the pass's own work, measured in memory; the file's
remaining 15 to 35 ms is SQLite's checkpoint, filed as `B232` (no
milestone). Recorded as V14 in the plan, open to the maintainer's
veto; the Goal and the two measured criteria in the description
reworded to match. The lead's decision, not the executor's. No code
changed for it.
- 2026-10-13 review round 1 at d2707d78: exit back, 1 finding (sync.md:297-300 gives the full account's fold a false reason for sealing in one step; it runs inside an ordinary sync's step and seals every queued record; the true reason is V9's: full account only, at most once a minute, still grows), 4 nits (a missing full stop in calls.rs:14; a missing blank line in seal.rs:120; application-api.md's "before" row narrates history and was measured with another arrangement; the result's live count), no RFC; the reviewer ran its own probes (9 mutations, both measurements, a checkpoint-off probe confirming V14's cause: slowest keystroke 13 ms with the checkpoint off). The lead folds the nits into round 2.

## Review round 1

```yaml
finding, sync.md's reason for the fold: fixed. The fold now has V9's
  reason: it runs in an ordinary sync's step, on a full account only,
  at most once a minute, and still grows with what is queued
calls.rs:14 full stop:            fixed
seal.rs blank line:               fixed
application-api.md before/after:  the "before" row and the 390 ms
  aside removed; the doc states the current figures and the file's
  cause. The comparison stays in 50-result.md, with the reviewer's
  base run under the same arrangement
live count:                       corrected in 50-result.md: 37 pass
  with the maintenance compose file sync.md describes; without it the
  collected-purge case fails on its wait (36 + 1)
rebase: onto fee46e69 (B170). One conflict,
  keepclone-core/tests/application_record.rs: both sides appended tests
  at the end and an import each (Health, LogLevel; Arrival); both kept.
  calls.rs, error.rs and application-api.md merged on their own;
  B170's call_lost ends a pass waiting on a continue as it ends one
  waiting on a request (record_lost cancels the engine's plan either
  way). Folded into one commit; Definition of done run again in full.
```
- 2026-10-13 review round 2 at cac8f57f: exit accept, 0 findings, no RFC; the reviewer range-diffed the rebase, read call_lost against RecordStep::Continue, ran the gates (1922 passed, 0 failed, 62 ignored) and the core measurement once (memory 12.1 ms, file 32.9 ms at load 9).
