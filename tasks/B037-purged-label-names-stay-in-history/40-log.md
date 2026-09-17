# Log — B037

## Phase A — the cut in the document

Baseline before the first edit, on the branch's tip: `cargo fmt --check`
clean, `cargo clippy --all-targets -- -D warnings` clean, `cargo test`
green (433 passed, 0 failed, 19 ignored — the live tests).

### What Loro actually does, measured before the code was written

Three facts were probed against loro 1.16 rather than assumed. They
decide the shape of the cut check and belong in `document.md` in Phase E:

- **A device holding the pre-cut history merges a cut checkpoint
  cleanly** — no error, nothing pending, and the merge leaves that device
  still holding the changes the cut exists to drop. So the refusal has to
  be the crate's own: `MapRecord::import` compares the blob's
  `start_frontiers` with `shallow_since_frontiers()` and refuses anything
  else with `BehindCut`. Reachability, which a note's `horizon::reaches_cut`
  checks, is the wrong question here — a reachable cut is exactly the
  dangerous case.
- **`ExportMode::Snapshot` on an already shallow document exports a
  ShallowSnapshot at the same root.** A record that has cut therefore
  keeps its root through `export_local` → storage → `from_local`, and its
  own cut echoed back from the server compares equal and imports as a
  no-op. Without that, every pass would rebuild (the plan's "cut chases
  its own tail" risk).
- **A full-history checkpoint carries the label name in the clear in its
  raw bytes** (Loro does not compress it away at these sizes), so the
  byte-search proof does not pass vacuously: the same `holds(bytes, name)`
  helper finds the name in the uncut checkpoint and not in the cut one.

### Where the plan was adapted

- **A purged id accepts the `purged` entry, not "no write at all".** The
  plan says every write path refuses a purged id. Taken literally that
  breaks the rebuild: a device that purged beyond the cut replays both
  the marker and the bare entry, and with the marker written first the
  entry write was skipped, leaving the *cut's* `active:<name>` in the
  record's state. Caught by
  `a_purge_made_before_the_cut_survives_the_rebuild`. The rule
  implemented is "a purged id takes nothing but the purge", which also
  lets the purge itself and the repair go through the one `write`
  choke point instead of a second bypassing one.
- **`Labels::rename` answers `false` for a purged id** rather than
  answering `true` while the guard silently drops the write.
- **One `MapRecord::cut()`** does the export and replaces the record by
  the bytes it answers, instead of a separate `export_cut` plus a
  compaction step: the seal needs the pushed row and the stored document
  to be the same cut, and two calls would only re-derive it.
- `tests/sync_surface.rs` was left alone: it drives a note through
  `Session`, and the map record's surface is covered in
  `tests/map_record.rs`. No other file in *Files to Modify* for this
  phase went untouched.

### What Phase B needs to know

Nothing from this phase: no backend file was touched, and `cuts_history`
on the wire is Phase B's to add. The one thing worth carrying over is the
Phase C consequence below — the server keeping a cutting record's single
checkpoint is what makes the older, name-carrying checkpoints go away,
and the client side of it is now in place.

### What Phase C picks up

The document crate's surface, all of it new and unused so far:

```yaml
MapRecord::cut() -> Vec<u8>:
  the bytes for the outbox row, and the record replaced by them. Store
  `to_local()` after it in the same transaction.
MapRecord::rebuild(&cut) -> Rebuild { record, replayed }:
  blank ⊕ cut on this device's peer, plus `ReplayedEntries`
  (key -> this device's value) for the keys whose changes the cut does
  not hold. The keys come from the changes, never from comparing states.
Labels::replay / Devices::replay / Settings::replay(&replayed, at):
  write the replay back through each view's own rules.
Labels::repair_purged(at) -> bool:
  writes `purged` back over a name left under a marked id; run it where
  `collapse_duplicate_names` runs. It removes a name, so the record is
  `cut_due` when it answers true.
MapRecord::import:
  now `Err(BehindCut)` for a checkpoint cut anywhere but this record's
  own root — that is the signal to rebuild. Reaches the engine through
  `RecordDocument::import` unchanged.
```

Two consequences for the engine:

- `Labels::purge` now writes **two** keys (the marker and the entry), so
  a purge is two changes, and a record's entry set no longer equals its
  key set. Anything counting keys has to skip `purged/…`.
- A record that has cut exports **every** later checkpoint at that cut's
  root. A device that has not yet rebuilt refuses such an ordinary
  checkpoint with `BehindCut` too, and has to rebuild on it. The rebuild
  path is therefore not reached only by a row marked `cuts_history`.

### Gate

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test                                 448 passed, 0 failed,
                                                      19 ignored
```

Not run, and why: `./gradlew test` (no backend code in this phase),
`wasm-pack build` (the storage pragma is Phase D), the live sync and
convergence tests (Phase E, and they need a stack), `cairn adr check`
(Phase E's decision pass).

`cairn arch check` ran in the commit hook: **10 findings, all of the
"unused" kind** — `may_depend_on` edges in the core's slice registries
with no import going through their `via`. That is the branch's baseline
this phase inherited, unchanged by it, and it is what the *Definition of
done* means by "nothing beyond the unused notices already there".

## Phase B — The server keeps one checkpoint

Baseline before the first edit, on Phase A's tip: `cd backend &&
./gradlew test` green, 192 tests, 0 failures.

### Where the plan was adapted

- **No new statement in `SnapshotsRepository`.** *Files to Modify* expects
  "compact keeping one checkpoint" there, but `compact` already takes
  `checkpointsKept`, so the cut is a depth of one through the parameter
  that is already the rule. A cut and an ordinary push then delete by the
  same SQL and only the number differs — which is also what keeps the
  full-account measurement honest, since `growthAfterCompaction` runs the
  very statements the push will run and now runs them at the cut's depth
  without knowing it.
- **`cuts_history` is refused on a delta only when it is true.** A delta
  carrying `false` is stored, unlike `pulled_through_seq`, where any
  presence is refused. Absent and false say the same thing about a
  boolean, and a client serializer that emits the field on every row
  would otherwise be refused for saying nothing. Phase C may rely on
  this.
- **`backend/tool/smoke_test.py` gained two checks**, though *Files to
  Modify* does not name it: `backend/CLAUDE.md` requires a smoke check
  for any new guarantee, and the guarantee is new even though the
  endpoint is not.

### The claims, and which of them are load-bearing

The three the phase exists for fail without the change — checked by
neutering `checkpointsKeptFor` and `cutFault` and re-running the two
classes: `a checkpoint that cuts leaves its record that one checkpoint`,
`a delta claiming to cut history is refused for its record only`, and
`a full account accepts a checkpoint that cuts its record's history`.
The other five are guards that pass either way by construction (another
record untouched, a delta above the position kept, a replay compacting
nothing, a delta saying it cuts nothing stored, and nothing of the flag
in a dump).

### What Phase C needs to know

```yaml
wire field:      cuts_history          # snake_case on the wire, as ever
dto property:    cutsHistory           # backend SnapshotDto, Boolean
default:         false; absent == false
valid on:        a checkpoint. true on a delta is refused
refusal reason:  cuts_history_unexpected
refusal field:   cutsHistory           # the camelCase property name, as
                                       # `pulledThroughSeq` already is
refusal scope:   per record — the siblings of a refused row get
                 record_group_refused, like every other shape refusal
refusal order:   envelope shape, then kind/position, then the flag. A
                 delta carrying both a position and the flag comes back
                 pulled_through_seq_unexpected, not cuts_history_unexpected
```

What the push then does, for `FakeServer` to mirror:

- keeps **that record's** newest checkpoint alone — the one just stored —
  and touches no other record;
- still deletes only that record's deltas at or below
  `pulled_through_seq`, so a delta pushed between the writer's pull and
  its cut survives the cut;
- **compacts nothing on a replay.** Compaction follows a checkpoint the
  push stored, and a replayed row is not one. So a `cuts_history` push
  that is retried after another checkpoint landed does not delete that
  newer checkpoint — and, the other way round, the
  `pulled_through_seq_behind_checkpoint` retry has to carry the flag on
  the *new* row it seals, because replaying the old one cuts nothing;
- stores the flag nowhere: no column, and no field on a pulled row;
- is charged what it adds net of what it frees, measured at the cut's
  depth, so a cutting checkpoint is a way out of a full account.

`keepclone.sync.checkpoints-kept` keeps its default of 3 for every push
that does not say `cuts_history`.

### Gate

```text
cd backend && ./gradlew test    200 tests, 0 failures (192 at baseline)
```

Not run, and why: the three core commands (no Rust touched in this
phase), `wasm-pack build` (Phase D), the live sync and convergence tests
and `python3 tool/smoke_test.py` (both need a running stack of this
branch — Phase E), `cairn adr check` (Phase E's decision pass, though it
was clean in the commit hook).

`cairn arch check` in the hook: the same **10 "unused" findings** Phase A
recorded, unchanged by this phase.

## Decision from the driving session — 2026-09-17

The maintainer asked whether the purge marker means a name stays stored
and only the clients look away, and whether account records need any
history at all from a product perspective. Answered: the marker settles
the resurrection race, the cut is what removes the name, and the server
holds only ciphertext plus `seq`/`record_id`/`kind`/`client_change_id`.
**The prepared plan stands** — account records keep their history back to
the last cut; the "never keep any history" variant was declined.

One residual the plan does not name and **Phase E's `doc/security.md`
paragraph must**: a rename written on a device that had not seen the
purge puts a *new* name on the server in its own delta. It leaves at the
next sync in which some device sees both and writes the purge back — a
removing write, so a cut — but between those two syncs the account stores
a name for a label the user deleted. One sync round, not forever.

## Phase C — The engine cuts and rebuilds

Baseline before the first edit, on Phase B's tip: `cargo fmt --check`
clean, `cargo clippy --all-targets -- -D warnings` clean, `cargo test`
green (448 passed, 0 failed, 19 ignored), matching Phase A's figure.

### What Loro does that the plan did not anticipate

**A whole-history checkpoint written without the cut is refused exactly
as a pre-cut delta is.** Probed against loro 1.16: a record that has cut
answers `ImportUpdatesThatDependsOnOutdatedVersion` —
`DocumentError::BehindCheckpoint` — to `ExportMode::Snapshot` bytes from
a device that never saw the cut, and applies none of it. So the plan's
"a map record's *delta* refused `BehindCheckpoint` is dropped" has to
cover **every row kind**: the drop is keyed on the record being an
account record, not on `kind`. Quarantining such a checkpoint would
freeze the record for good, since the writer's next checkpoint is another
whole history and equally unimportable — which is the same reason the
plan gives for dropping a delta. Named in `apply.rs`'s module doc; Phase
E's `core/doc/architecture/sync.md` and `document.md` sections must carry
it, because a reader would otherwise rediscover it by freezing a record.

Its consequence, proven in
`a_whole_history_written_without_the_cut_is_let_go_and_replayed`: the
receiver cuts again, its cut takes the writer's row off the server, and
what that row carried comes back when the writer rebuilds on the cut and
replays. Convergence holds; the round trip costs one extra pass.

### Where the plan was adapted

- **The rebuild's two conditions are one.** The plan sets `cut_due` when
  the cut does not hold changes this device had, and `due_at` only when
  the replay wrote. A replay that writes nothing leaves the rebuilt
  record byte-identical to the cut, so a cut owed then would push a
  checkpoint identical to the one just pulled and make every other device
  rebuild on *that* — the plan's "cut chases its own tail" risk, per
  device, forever. Both are therefore keyed on the replay having written
  (`Rebuilt::wrote`), which is also the only case where the rebuilt
  record's root holds a value the state no longer does. Guarded by
  `a_record_that_has_cut_pushes_nothing_on_a_quiet_pass`.
- **Migration 0004 adds two columns, not one.** *Files to Modify* names
  `sync_records.cut_due`; step 2's "mark the outbox row `cuts_history`"
  needs `sync_outbox.cuts_history` as well, or a cut sealed before a
  failed push would go out as an ordinary checkpoint after a restart.
  Proven by `a_cut_whose_push_did_not_land_still_cuts_when_it_does`.
- **A record owing a cut but no edit is sealed only when a checkpoint may
  be written.** `records_owing` reads `due_at`, which an exit flush
  clears while leaving `cut_due` set, so `seal_owed` also walks
  `records_cutting`. Sealing those unconditionally would queue an empty
  delta on every pass for a frozen record, so `seal_carried_cut` seals
  nothing unless `kind_for` answers `Checkpoint`.
- **The purged-entry repair is wired here, not in Phase D.** No phase's
  checklist claims it, but design point 6 puts it "where
  `collapse_duplicate_names` runs" and the write removes a name, which is
  this phase's machinery. `collapse_duplicate_labels` became
  `keep_labels`: repair first (a purged id is no active label, so what it
  writes is never collapsed), then collapse, and `mark_cut_due` when the
  repair wrote.
- **The facade says it through one method.** `write_records` keeps its
  signature; `write_records_removing_a_name(edits, removing_a_name)` is
  beside it and marks only the records whose merge actually changed
  something, so a rename to the name already in force cuts nothing. In
  `keepclone-core`, `edit_labels` takes a `Write` enum, which is what
  keeps `trash_label` and `restore_label` out of the cutting path.
- **`BehindCut` no longer needs a note's row.** The variant that carried
  a note's fork is now two — `NoteBehindHorizon` and `RecordBehindCut` —
  so the two answers to one refusal are named rather than read off a
  type test.

### What could not be driven on the fake

`reseal_after_pull` and `fold_queued_into_checkpoints` carry a dropped
cut row's flag back to the record (`record.cut_due |= row.cuts_history`),
as step 3 asks. The `pulled_through_seq_behind_checkpoint` path could not
be made to exercise that line: the pull the retry performs always brings
that record's newer checkpoint, which either rebuilds the record or is
let go — and both leave the record owing a cut in their own right, so the
reseal is a cut whatever the dropped row said. The line stays because the
account-full fold and a future refusal ordering can reach it; it is the
one branch of this phase no test pins.

Also not proven here: the `FakeServer`'s `cuts_history_unexpected`
refusal on a delta. The engine never sends the flag on a delta, so
nothing on this side can drive it; it mirrors Phase B so a hand-made push
in a later phase finds the server's answer, not a lie.

### What Phase D picks up

```yaml
store::mark_cut_due(db, record_id):
  the one way to say a record owes a cut outside a write. A merge that
  brings another record's entries into the adopted one is a removing
  write in the same sense — Phase D step 1's "a merge marks the adopted
  record cut_due" is this call, after merge_edit.
SyncEngine::write_records_removing_a_name(edits, removing_a_name):
  the engine-level door. Only records whose merge changed something are
  marked.
rebuild::on_cut:
  drops the record's outbox and quarantine rows. A Phase D merge that
  runs in keep_account_records is ordered after the pull, so it never
  races it.
keep_labels (account_records.rs):
  where republish's per-record work for labels now lives; the repair and
  the collapse are both in it.
```

Two facts worth carrying:

- A cut record's **state**, not its history, is what a checkpoint carries
  after the cut. A losing record merged into the adopted one therefore
  brings its whole history with it, which is why that merge owes a cut.
- `Labels::purge` writes two keys, so the labels record's entry set and
  its key set differ. `Labels::entries` already skips `purged/…`; any new
  code counting keys has to as well.

### Gate

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test                                 459 passed, 0 failed,
                                                      19 ignored
```

Not run, and why: `./gradlew test` (no backend file touched — `git diff
--stat backend` is empty), `wasm-pack build` (the storage pragma is Phase
D's), the live sync and convergence tests (Phase E, and they need a stack
of this branch), `cairn adr check` (Phase E's decision pass).

`cairn arch check`: the same **10 "unused" findings** Phases A and B
recorded, unchanged by this phase. `git diff --stat frontend` is empty
and no `Cargo.toml` changed, so the no-new-dependency and untouched-shell
boundaries hold.

## Phase D — The account's other copies

Baseline before the first edit, on Phase C's tip: `cargo fmt --check`
clean, `cargo clippy --all-targets -- -D warnings` clean, `cargo test`
green (459 passed, 0 failed, 19 ignored), `wasm-pack build bindings/wasm
--release --target web` builds.

### What Loro does that changes how a merge has to be written

**A cut keeps the change each peer holds at the record's frontier.**
`MapRecord::cut()` is `ShallowSnapshot(own frontiers)`, and Loro cannot
cut inside a change: every change an op of the frontier belongs to stays
in the bytes. Probed against loro 1.16, three ways:

```yaml
import a foreign history, then cut:        the name is still in the cut
import two deltas of one peer, then cut:   still there — Loro merges a
                                           peer's consecutive changes into
                                           one, so the whole history is
                                           one boundary change
import, then write locally, then cut:      gone. The local write depends
                                           on everything imported, so this
                                           device's own change is the only
                                           frontier and the rest are
                                           ancestors
```

The purge and rename paths are the third case — the write that removes
the name is this device's own and is what makes the frontier — so the cut
Phases A–C built is sound. A merge is the first case, and the plan's
"a merge brings that record's history into the adopted one, so it owes a
cut too" does not hold as written: the cut would carry the merged history
along. Caught by `a_merge_cuts_the_adopted_record_so_a_name_it_brings_in_does_not_stay`,
which failed with the history merged in and passes with the replay below.

**Phase E must carry this into `core/doc/architecture/document.md`** as a
trap beside the two Phase A found: a reader who writes "merge the other
record and cut" will otherwise ship a cut that keeps what it was for.

### Where the plan was adapted

- **A merge replays entries; it does not import changes.** `merge_into`
  reads the losing record's entries, writes them into the adopted record
  through `Labels::replay` / `Devices::replay` — the same door the rebuild
  uses — and hands the result to `merge_edit`. So the adopted record takes
  in this device's own writes and none of the losing record's history,
  which is also what the plan's wording ("merges its entries") asks for.
  The record is still marked `cut_due` when the merge wrote: replaying an
  entry can put a `purged` over a name the adopted record still had.
- **`delete_from_account` keeps no document.** The tombstone row is a
  blank `RecordRow` rather than the old row with `tombstoned = true`
  (which is what `SyncEngine::delete_record` writes), because the
  document is the thing that carries the names.
- **`Reader` gained `settings_id`.** The tombstone path has to know which
  record the entries belong in; the four construction sites pass
  `&self.settings_id`.

### A residual the maintainer may want to weigh

A device deletes a record the settings do not point at **as it reads the
settings now**. Where F098 left such a record on the server, a device
whose settings are stale can now take one off the account. The window is
narrow — a device pulls the pointer write and the record's rows in the
same drain, and `keep_account_records` runs after it — but it is no
longer nil, and the tombstone merge is what limits the damage: the
entries reach the adopted record before the record is forgotten.

### What Phase E picks up

```yaml
docs:
  core/doc/architecture/document.md: the frontier trap above, beside the
    two Phase A named
  doc/architecture/account-records.md: the replacement wording the plan
    already writes out, plus that the merge writes entries rather than
    changes — that is why a merged record's history does not survive
  core/doc/architecture/storage.md: the pragma, and that it is a property
    of the connection rather than of the file, so `Storage::open` sets it
    and no migration can
claims not covered here:
  the live proof (step 4 of Phase E) and the ADR edits
```

### Gate

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test                                 464 passed, 0 failed,
                                                      19 ignored
cd core && wasm-pack build bindings/wasm --release --target web   builds
```

Not run, and why: `./gradlew test` (no backend file touched — `git diff
--stat backend` is empty), the live sync and convergence tests (Phase E,
and they need a stack of this branch), `cairn adr check` (Phase E's
decision pass).

`git diff --stat frontend` is empty and no `Cargo.toml` changed, so the
no-new-dependency and untouched-shell boundaries hold.

## Phase E — Docs, the decision, and live proof

Baseline before the first edit, on Phase D's tip: `cargo fmt --check`
clean, `cargo clippy --all-targets -- -D warnings` clean, `cargo test`
green (464 passed, 0 failed, 19 ignored), `cairn adr check` no findings,
`cairn arch check` the same 10 "unused" notices, `roady task check` no
findings.

### The stale-settings residual is a bug, and it is fixed

Phase D's residual — a device whose settings pointer is stale can delete a
record off the account — is not benign, and the chain was worked out
before anything was written:

```text
A pushes settings(->L1) + L1.  B pushes settings(->L2) + L2, and its
settings row alone is refused (pulled_through_seq_behind_checkpoint, or a
pull that lands between the two records of one batch).  C drains in that
window: it holds L1, L2 and a pointer at L1, merges L2 into L1 and
DELETEs L2.  B's settings row lands; the account converges on L2.  B, not
stale, merges L1 into L2 and DELETEs L1.  Both records are tombstoned;
the tombstone merge cannot help, because the record it would merge into
is the one the other device deleted.  Every label is gone.
```

**The rule implemented**: every device merges a record the settings do not
point at, because no entry may be lost; the DELETE is the creator's alone.
The one write that can ever name a record in the settings is the one its
creator made in the transaction that created it, so a creator whose own
settings name another record knows its own lost by an order no later write
reopens — the only reading of the race that is final, and a deletion
cannot be taken back. `republish` skips `delete_from_account` for a record
`created_here` is false on; the reasoning is the module doc and the trap
"Only the record's creator takes it off the account" in
`doc/architecture/account-records.md`.

What it costs, named there: a record whose creator never syncs again keeps
its rows. That is the case of a device that is gone, and no worse than
F098 left it.

**Phase D's two tests had to be rebuilt.** Both drove a *creator-less*
record injected straight onto the server, which is exactly the case the
rule now leaves standing, so the helper went and a pointer race that
really reaches the server took its place — `both_records_reach_the_server`
makes the phone push through `flush_on_exit` after an earlier drained
pull, so it sends its own record without first reading the laptop's
pointer and dropping it. Worth knowing: a device that has *pulled* the
winning pointer discards its own losing record at step 5, before step 8
ever pushes it, so a losing record can only reach the server when its
creator pushed before it read the pointer. That is also why the injected
record was never a faithful model.

The guard is load-bearing: with it neutered,
`a_device_that_did_not_create_a_record_leaves_it_on_the_account` and
`a_tombstone_carries_a_record_the_settings_left_into_the_adopted_one`
both fail.

### The live proof

`a_label_deleted_for_good_leaves_no_copy_of_its_name` in
`live_convergence.rs`, against a stack of this branch. It needed two
things of `live_support`: `opened_log()`, every row the server holds
opened with the account's keys, and `stored_bytes()`, the device's
database file — the account has no other way to be searched for a name,
and `Account` exposes no document bytes. Both searches carry a control
name the account still has, so neither can pass because the search never
worked.

### Where the plan was adapted

- **`doc/architecture/account-records.md` keeps the settled sentence and
  gains a qualifier.** The plan's replacement wording says the merging
  device deletes the record; the rule above narrows that to its creator.
  The sentence is used as written and the sub-section beside it says which
  device performs it, rather than editing settled wording.
- **`core/doc/architecture/sync.md` needed one word changed outside the
  plan's list**: "another whole history" in the new section, because the
  gate's `grep -rn "whole history"` line covers that file.

### Gate

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test                                 465 passed, 0 failed,
                                                      20 ignored
cd backend && ./gradlew test                          BUILD SUCCESSFUL (all
                                                      tasks up to date: no
                                                      backend source changed
                                                      in this phase)
cd core && wasm-pack build bindings/wasm …            builds
live_sync + live_convergence --ignored                20 passed, 0 failed
cairn adr check                                       no findings
cairn arch check                                      the same 10 "unused"
roady task check                                      no findings
every narrow grep line                                as the gate asks
```

`backend/tool/smoke_test.py` is in no task's gate; run against the stack
anyway it was 116/119, the three failures all the CORS preflight checks,
which assume the default web port and were given one of this branch's
own. Not a claim of this task.
