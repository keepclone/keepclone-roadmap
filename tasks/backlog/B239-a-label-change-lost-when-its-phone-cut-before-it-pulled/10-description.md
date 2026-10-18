# Keep a label renamed, trashed or restored on one phone when that phone sealed its own cut before it pulled the other phone's

# Abstract

Two phones sync at nearly the same moment: one renamed "errands" to
"chores", the other moved a label to "Deleted labels". If the first
phone's push of its change is refused because the other phone's landed
first, its rename can be dropped for good when it retries: both phones
show "errands" and nothing says the typed name is gone. A change the
person made disappears without a trace; it exists today for a rename
and, since B235, also for a trash and a restore.

# Context

Found in the review of B235 (its `40-log.md`, "Review round 1",
signal). B235's plan named it as a Risk and said to file it rather than
widen that task. **Not probed**: everything below is read from the code
and the docs.

The mechanism, as the reviewer understands it:

```yaml
1. Phone A writes a cutting change (rename, trash, restore, purge) and
   its record owes a cut (cut_due).
2. A's pass pulls, then seals: the seal exports a shallow snapshot at
   the record's own frontier and replaces A's local document by it
   (core/doc/architecture/sync.md, "A write that cuts its record's
   history"). A's change now sits at or below the record's root.
3. Phone B pushed its own cut between A's pull and A's push, so the
   server refuses A's checkpoint (pulled_through_seq_behind_checkpoint).
4. A's retry pulls to drain (push.rs retry_behind_checkpoint,
   reseal_after_pull). B's cut has another root, so the import answers
   BehindCut and A rebuilds on B's cut (rebuild.rs).
5. The rebuild replays only the keys changed beyond the shared version,
   clamped up to A's own root (map_record.rs shared_version,
   keys_beyond). A's change is below that root, so it is not among the
   replayed keys, and Labels::replay
   (keepclone-document/src/account/labels.rs) never writes it back.
6. A ends on B's cut alone; A's change is gone on both phones.
```

```yaml
known:
  - the path exists today for a rename, a purge and a device rename
    (every write that cuts)
  - B235 makes a label's trash, its restore and a create that brings a
    trashed label back cut too, so they now take the same path
  - B235's race tests did not hit it in 39 runs: the fake server answers
    one pass at a time, so no push lands between another's pull and push
assumed:
  - step 4: that the retry's pull reaches the rebuild with the document
    already replaced by A's own cut, not the document from before the
    seal
open_questions:
  - is it reachable as read, and where exactly is the change lost?
  - the fix: keep the pre-seal document until the cut is acknowledged,
    or replay from the outbox row's change, or something else
  - sync.md, "A row an account record cannot reach back to is let go":
    "a device that pushed an edit concurrent with a cut and never syncs
    again has nobody to replay it" is the accepted cost; is this path
    the same cost or a different one?
```

The probe an executor writes first: in `keepclone-sync`'s tests (or
`application_label_race.rs`), two devices each make a cutting change of
one label; device A pulls and seals; device B then syncs to the end;
only then is A's push sent, so the server refuses it as behind B's
checkpoint and A retries. Assert that A's change survives on both
devices, in both peer orders. If the fake server cannot hold A's push
until B has pushed, that hook is the first thing to add.

# Goal

A label change made on one phone survives when that phone's cut is
refused because another phone cut the record first, so both phones end
on the outcome ADR-0018 "The labels record" gives for the two changes.

# Acceptance Criteria

- A test drives the interleaving above (A pulls and seals, B cuts and
  pushes, A's push is refused and retried) for a rename, a trash and a
  restore on A, against a cutting change of the same label on B, in
  both peer orders.
- In every case both phones end on the merge ADR-0018 "The labels
  record" gives: A's change is not lost.
- A purge and a device rename on A survive the same interleaving, or
  the task says why they cannot be lost this way.
- If the path turns out unreachable, the result shows the probe and
  the docs say why, and the task ends there.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- B235 `30-plan.md`, Risks: "A device that sealed its own cut before
  pulling another's already holds its change below the record's root"
- B235 `40-log.md`, "Review round 1", the signal; `50-result.md`,
  Follow-up
- `core/crates/keepclone-sync/src/push.rs` `retry_behind_checkpoint`
- `core/crates/keepclone-sync/src/rebuild.rs`
- `core/crates/keepclone-document/src/loro/map_record.rs`
  `shared_version`, `keys_beyond`
- `core/crates/keepclone-document/src/account/labels.rs` `Labels::replay`
- `core/doc/architecture/sync.md`, "A write that cuts its record's
  history" and "`pulled_through_seq_behind_checkpoint` is a retry, not a
  refusal"
