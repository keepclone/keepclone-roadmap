# Keep a label renamed, trashed or restored on one phone when that phone sealed its own cut before it pulled the other phone's

# Abstract

Two phones sync at nearly the same moment. One renamed "errands" to
"chores"; the other changed any label in a way that cuts the labels
record (a rename, a trash, a restore, a delete for good). If the first
phone's push is refused because the other phone's landed first, the
rename is dropped for good when it retries: both phones show "errands",
and nothing says the typed name is gone. The same happens to a trash, a
restore, a delete for good (the deleted label comes back) and a device
rename. In Google Keep a label renamed on one phone is never lost
because another phone did something to the labels.

# Context

Found in the review of B235 (its `40-log.md`, "Review round 1",
signal). B235's plan named it as a Risk and said to file it rather than
widen that task. Prepared from the code at `main` `dd3a1423`; **not
probed**: the first step of the plan is the probe.

The mechanism, checked against the code:

```yaml
1. Phone A writes a cutting change; its record owes a cut (cut_due).
2. A's pass pulls, then seals. The seal exports a shallow snapshot at
   the record's own frontier and stores those bytes as A's document in
   the same transaction (seal.rs Sealer::seal_as, cut_of). From here A
   holds its change only in the state at the record's root.
3. Phone B's cut reaches the server first: between A's pull and A's
   push, or later, when A's push never reached the server.
4. The server refuses A's checkpoint (pulled_through_seq_behind_checkpoint).
   A's retry pulls (push.rs answered_by_pulling); or A's next pass pulls.
5. B's cut has another root, so the import answers BehindCut and A
   rebuilds on it (apply.rs, rebuild.rs on_cut). The rebuild drops A's
   queued cut row (forget_rows_of).
6. The rebuild replays only the keys changed beyond the newest version A
   shares with the cut, clamped up to A's own root (map_record.rs
   shared_version, keys_beyond). A's change is at or below that root, so
   it is not replayed, and Labels::replay never writes it back.
7. A ends on B's cut alone; A's change is gone on both phones.
```

```yaml
known:
  - every write that cuts takes this path: a label's rename, trash,
    restore, a create that brings it back, a delete for good, a device
    rename; and every cut the engine owes on its own (a rebuild that
    wrote, a row let go, an adopted record)
  - B's change need not touch the same label: any cut of the record
    rebuilds A, and A's change is replayed from changes, never from
    comparing states
  - the outbox row cannot help: it holds the same cut, nothing more
  - B235's race tests did not hit it in 39 runs: the two-device tests
    answer one pass at a time, so no push lands between another's pull
    and push
unknown:
  - whether Loro keeps A's own last change above the cut's root (the
    trap "A cut keeps every change a peer holds at the record's
    frontier" keeps it in the bytes). If it does, step 6 replays it and
    nothing is lost; the probe decides
```

Decided (open to veto, `30-plan.md`): the record keeps its document as
it stood before a cut the server has not stored, and a rebuild reads
that history; it goes when a cut of the record is stored. Until then a
removed name stays in the device's database, as it stays on the server.
This is not the cost ADR-0040 r13 accepts ("a device that pushed an
edit concurrent with a cut and never syncs again"): A syncs, and loses
its edit to its own cut.

# Goal

A change made on one phone survives when that phone's cut is refused,
or never arrives, because another phone cut the record first. Both
phones end on the outcome ADR-0018 "The labels record" gives for the two
changes, as they do when neither phone had sealed first.

# Acceptance Criteria

- A test drives the interleaving (A pulls and seals, B cuts and pushes,
  A's push is refused and retried) for a rename, a trash and a restore
  on A against a cutting change of the same label on B, in both peer
  orders, with either device as A.
- In every case both phones end on the merge ADR-0018 "The labels
  record" gives: A's change is not lost.
- A's change also survives when B's cut changed another label only.
- A delete for good and a device rename on A survive the same
  interleaving.
- A's change survives when A's cut never reached the server and B's cut
  is pulled by A's next pass.
- Once the server has stored a cut, the device keeps no history from
  before it: a name the cut removed is not in the device's database.
- If the probe shows the path loses nothing, the probe stays as tests,
  the docs say why, and the task ends there.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean; the race file passes 20 runs.

# Evidence

- B235 `30-plan.md`, Risks: "A device that sealed its own cut before
  pulling another's already holds its change below the record's root"
- B235 `40-log.md`, "Review round 1", the signal; `50-result.md`,
  Follow-up
- `core/crates/keepclone-sync/src/seal.rs` `seal_as`, `cut_of`
- `core/crates/keepclone-sync/src/push.rs` `answered_by_pulling`,
  `retry_behind_checkpoint`
- `core/crates/keepclone-sync/src/rebuild.rs` `on_cut`
- `core/crates/keepclone-document/src/loro/map_record.rs`
  `shared_version`, `keys_beyond`
- `core/doc/architecture/sync.md`, "A write that cuts its record's
  history" and "`pulled_through_seq_behind_checkpoint` is a retry, not a
  refusal"
- `core/doc/architecture/document.md`, "A cut keeps every change a peer
  holds at the record's frontier"
