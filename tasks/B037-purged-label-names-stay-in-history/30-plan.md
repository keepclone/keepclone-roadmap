# Plan — B037

Prepared 2026-09-17 with the maintainer absent. Every decision below was
taken by the preparing agent against the code, the ADRs and F098's
result; each one marked **(vetoable)** is a default the maintainer may
overturn, and none of them is irreversible before this task ships —
nothing has shipped at all, so breaking the wire, the backend or the Dart
app is allowed where it makes the design simpler.

# Analysis

## What holds a purged label's name today

```yaml
server:
  labels record checkpoints:  MapRecord::export_checkpoint is
    ExportMode::Snapshot — the whole history. The server keeps the three
    newest (keepclone.sync.checkpoints-kept), so three copies of the
    history that holds "active:<name>"
  labels record deltas:       every delta above the newest checkpoint's
    pulled_through_seq; each carries the map op that wrote the name
  a losing labels record:     the pointer race leaves one on the server
    "unread, rather than being deleted" (doc/architecture/account-records.md)
device:
  sync_records.document:      RecordDocument::to_local — MapRecord's full
    snapshot, history included
  sync_outbox.envelope:       sealed rows not yet stored
  sync_quarantine.envelope:   sealed rows this build could not apply
  the database file:          SQLite frees a page without zeroing it
```

## The code that decides it

```yaml
core/crates/keepclone-document/src/loro/map_record.rs:
  export_checkpoint      -> ExportMode::Snapshot  (whole history)
  export_checkpoint_at   -> export_checkpoint     ("an account record never forks")
  compact_to             -> Ok(())                (nothing to drop)
  import                 -> no cut check; Loro parks a shallow snapshot
                            it cannot reach as `pending`
core/crates/keepclone-document/src/account/labels.rs:
  purge   writes LabelEntry::Purged over the entry; nothing stops a
          concurrent rename from winning the map's last-writer-wins
  rename  writes active(name) over any entry, purged included
core/crates/keepclone-sync/src/seal.rs:
  RowKind::Checkpoint -> export_checkpoint_at(horizon); pulled_through_seq
          = the cursor; a checkpoint needs a pull in the same sync
core/crates/keepclone-sync/src/apply.rs:
  import -> BehindCheckpoint => quarantined (frozen record);
            BehindCut => fork, for RecordType::Note only, else malformed
core/crates/keepclone-sync/src/compact.rs:
  compacts notes only, after a checkpoint is retired and nothing holds them
core/crates/keepclone-sync/src/account_records.rs:
  republish merges a record this device created into the adopted one and
  then forgets it only if it never left the device
backend .../sync/SyncService.kt, SnapshotsRepository.kt:
  compact(recordId, pulledThroughSeq, checkpointsKept) inside the push
  that stored a checkpoint
```

## What Loro gives us (1.16.0, already in the tree)

```yaml
ExportMode::ShallowSnapshot(frontiers): state plus the history after
  `frontiers`; F098 uses it for a note's horizon checkpoint
decode_import_blob_meta:   mode and `start_frontiers` of a blob, without
  importing it (keepclone-document/src/loro/horizon.rs::reaches_cut)
shallow_since_frontiers / shallow_since_vv: where this document's own
  history starts
export_json_updates(from_vv, to_vv): the changes between two versions as
  ops, so the keys a change touched can be read
import of a delta whose dependencies are before the document's shallow
  root: LoroError::ImportUpdatesThatDependsOnOutdatedVersion, which the
  crate already maps to DocumentError::BehindCheckpoint
```

# Implementation Strategy

## The shape: a write that removes a name cuts the record

A CRDT cannot delete one change out of a history, so the history is cut
instead. **Purging a label, renaming a label and renaming a device mark
the record `cut_due`** (vetoable: renames cut too, not only purges —
Keep's rename leaves no trace of the old name, and a user renaming a
label is as often hiding what it said as fixing a typo). The next sync
that has pulled seals that record as a **cut checkpoint**:

```text
SD  a label deleted for good, and what every other device does

 purging device                server                    other device
   purge_label ──▶ cut_due, name gone from the state
   pass: pull ────────────────▶|
   seal: drop the record's queued rows
         export a shallow snapshot at the record's own frontier F
         replace the local document by it (history gone here)
   push (checkpoint, cuts_history, pulled_through_seq = cursor)
                              ─▶| keep this checkpoint alone of the
                                 | record; delete its deltas <= position
                                 |───── pull ──────────────▶|
                                                            | root F != its own
                                                            | rebuild: blank ⊕
                                                            | checkpoint, then
                                                            | replay the changes
                                                            | the cut lacks
```

The checkpoint's bytes hold the map's **state** and no history, so the
name is in no row the account keeps. Everything else follows from that
one move.

## The eight design points

**1. The cut is at the writer's own frontier, never further back.** A
`MapRecord`'s cut is `ExportMode::ShallowSnapshot(self frontiers)` —
which is what `Document::export_checkpoint` already means for a note, so
the shape exists and only the map's spelling of it is new. A
device rebuilt from it starts its history there, so a delta written
against an earlier version can no longer be imported — which is what
makes the pre-cut history unreachable, and what the next points handle.

**2. A device rebuilds rather than merges, and keeps what the cut does
not hold.** A checkpoint of a map record whose `start_frontiers` differ
from this document's own shallow root is refused with
`DocumentError::BehindCut` (today `MapRecord::import` has no cut check at
all). The engine answers it by rebuilding, in the pull's transaction:
blank ⊕ checkpoint, then, for **every key touched by a change this device
holds that the checkpoint's version vector does not include**, the
device's own current value written on top, through the record's view so
its rules hold. A device with nothing beyond the cut rebuilds to exactly
the checkpoint. *Proof*: a device that renamed a label offline still has
that rename after the rebuild; a label another device renamed, which this
one never touched, keeps the other device's name (a state-by-state
comparison would silently undo it, which is why the replay is driven by
the changes and not by the values).

**3. A delta written before the cut is dropped, not quarantined.** Its
writer is behind the cut and will replay it after its own rebuild, so
holding it would freeze the record inbound and outbound for good (the
gate freezes a record with a quarantined row). The device that drops one
owes a cut of its own, which is what takes that row off the server.
**This contradicts [ADR-0024] as it stands** — a record that cannot be
applied is quarantined, not skipped — and the change is intended:
ADR-0024's reason is that a forward-only cursor makes a skipped row a
lost row, and here the row's content is not lost but replayed by the one
device that still holds the history it was written against. ADR-0040
already refines ADR-0024, and Phase E is where that paragraph says so.
Every one of ADR-0024's rationale claims is `logical`, so this is a
re-derivation rather than an escalation. *This
is the point where an edit can be lost for good*: a device that pushed a
delta concurrent with a cut and then never syncs again has nobody to
replay it — the same edit a CRDT would have merged. Accepted, because the
alternative is keeping the history the user asked to be rid of; named in
`doc/architecture/history.md` rather than left to be discovered.

**4. `cut_due` survives a crash and a refusal.** It is a column on
`sync_records`, written in the same transaction as the edit that removed
the name, cleared when the cut is sealed — and a queued cut row that is
dropped or resealed before the server stores it carries the cut to
whatever replaces it (the `pulled_through_seq_behind_checkpoint` retry
reseals as a cut, and so does the fold on a full account). An exit flush
that has not pulled may not write a checkpoint at all; it seals the edit
as a delta and the record stays `cut_due` for the next pass. So the name
can travel in a delta before the cut removes it — that delta is above no
checkpoint yet, and the cut's push deletes it with the rest.

**5. The server keeps one checkpoint when the push says so.** A pushed
checkpoint may carry `cuts_history: true`; the compaction that already
runs in that push then keeps **that checkpoint alone** of the record,
beside the usual deletion of deltas at or below `pulled_through_seq`.
Without it, the two older checkpoints the server retains would still hold
the name. `cuts_history` on a delta is refused `cuts_history_unexpected`,
the shape refusal beside `pulled_through_seq_unexpected`. The server
stores the flag nowhere, as it stores no position. What a host logging
requests learns is that some record dropped its history — it already
tells an account record from a note by traffic pattern
(`doc/security.md`, the three adversaries), and a dump learns nothing,
since nothing is stored.

**6. A purge is final.** Today a rename concurrent with a purge wins the
map's last-writer-wins by Lamport order and brings the label back under a
new name, which both breaks the promise and leaves a name behind. The
purge writes, beside the entry, a **marker key `purged/<label id>`**
(`true`, and nothing ever writes it false — the shape
`recovery_kit_saved` already uses). `Labels` reads any id whose marker is
set as `Purged` whatever the entry says, and a marker key is never read
as a label id, so the set of entries is what it was; `create`, `rename`,
`trash`,
`restore`, `collapse_duplicate_names` and the rebuild's replay write
nothing to such an id; and a device that finds a name in the entry of a
marked id writes `purged` back — one more name removal, so one more cut.
The repair runs where `collapse_duplicate_names` runs, in
`keep_account_records`. (Vetoable: the alternative is to leave the race,
which contradicts ADR-0018's "the name is gone" and Keep, where a label
deleted on the server cannot be renamed by anyone.)

**7. A record the settings do not point at is merged and deleted.** F098
left a losing labels record on the server "unread, rather than being
deleted, since a third device may have written into it"; it carries
names, so it cannot stay. Every device that holds one merges its entries
into the adopted record — not only the device that created it, which is
the case F098 covered — and the merging device deletes it from the
account in the same transaction (the pass's `send_deletes` sends the
DELETE, and the merge is already durable locally). A tombstone arriving
for a labels or devices record the settings do not point at is **merged
into the adopted record before the record is forgotten**, so a write
another device made into it is not lost. A merge brings that record's
history into the adopted one, so it owes a cut too. (Vetoable: it
overturns F098's "stays there, unread", whose premise — little data,
account deletion will remove it — does not survive a name the user
deleted.)

**8. The device's own file gives the page back zeroed.** `Storage::open`
sets `PRAGMA secure_delete = ON` on both backends, so the pages SQLite
frees when the record's document shrinks are not left holding the old
bytes. Proven on the `meta` table, where a value can be written,
overwritten and looked for in the file — the labels document itself is
Loro's encoding and may be compressed, so it is proven by decoding, not
by searching the file.

## What stays as it is

- A note's horizon, its fork, its copy and its notice: untouched. The cut
  is an account record's, the horizon is a note's, and they meet nowhere
  but in `RecordDocument`.
- The settings record is never cut: it holds pointers and two numbers,
  no name. It rebuilds like any map if it ever receives a cut.
- `trashed(<name>)` keeps the name on purpose — trashing is reversible.
  Purging the trashed label is what removes it.
- A label merged into another (`merged:<id>`) carries no name; the
  loser's spelling of a name the survivor still has is not a removal.
- A record frozen by a quarantined row this build cannot read keeps that
  row, and its cut waits for a build that can read it. Named in the docs,
  not worked around.

## Shapes rejected

```yaml
rewrite the labels record under a fresh id, move the settings pointer,
  DELETE the old one:
    no server change, but it overturns "the first id a device sees stays",
    needs the same replay machinery to carry another device's unsynced
    edits across two unrelated documents, and turns every purge into a
    tombstone plus a pointer write that a device must apply in order
cut every account-record checkpoint, so they keep no history at all:
    the simplest rule, but every concurrent edit then rebuilds, and
    ADR-0040 r10 (the maintainer's preference) has account records
    syncing as deltas and checkpoints like everything else
push the cut checkpoint three times to evict the retained ones:
    depends on the server's configured depth, and says the same thing to
    a watching host as a flag does, less honestly
POST /sync/snapshots:purge with the older checkpoints' seqs:
    the client does not know them — a pull sends the newest checkpoint
    only — so it would need a new read as well as a new write
keep the pre-cut deltas quarantined instead of dropping them:
    freezes the labels record on every device for good, since no later
    row can ever supply the history they need
```

# Files to Modify

```yaml
core/crates/keepclone-document:
  src/loro/map_record.rs:   export_cut (shallow at own frontier), the
                            rebuild (blank ⊕ checkpoint + the keys the
                            cut does not hold), compaction to the cut,
                            import refusing a foreign cut with BehindCut
  src/document.rs:          BehindCut's doc comment covers a map record
  src/account/labels.rs:    the purge marker, purged as terminal in every
                            write path, the repair, a replay entry point
  src/account/devices.rs:   a replay entry point (rename by key)
  src/account/settings.rs:  a replay entry point (set by key)
  tests/account_records.rs, tests/map_record.rs, tests/sync_surface.rs
core/crates/keepclone-storage:
  src/native.rs, src/web.rs (or lib.rs): PRAGMA secure_delete
  src/migrations.rs:        0004 — sync_records.cut_due
core/crates/keepclone-sync:
  src/store.rs:             cut_due on RecordRow, and its column
  src/seal.rs:              a cut_due record seals a cut checkpoint,
                            drops its queued rows, compacts the local
                            document in the same transaction
  src/wire.rs:              cuts_history on PushedRow
  src/push.rs:              the flag travels; the behind-checkpoint retry
                            reseals a cut as a cut
  src/apply.rs:             a map record's BehindCut rebuilds; a map's
                            BehindCheckpoint delta is dropped and owes a
                            cut; a tombstone for a non-adopted account
                            record merges before forgetting
  src/rebuild.rs (new):     the rebuild, beside fork.rs
  src/account_records.rs:   republish every non-adopted record, then
                            delete it; the purged-entry repair
  src/engine.rs:            the write that removes a name sets cut_due
  tests/account_records.rs, tests/support/fake_server.rs
core/crates/keepclone-core:
  src/account/labels.rs:    purge_label, rename_label, rename_device say
                            the write removes a name
  tests/account_sync.rs, tests/live_convergence.rs, tests/live_support/
backend:
  sync/dto/SyncDtos.kt:     cutsHistory on the pushed row, the refusal
  sync/SyncService.kt:      shape refusal, and the compaction depth
  sync/SnapshotsRepository.kt: compact keeping one checkpoint
  src/test/kotlin/**/sync/: the push and compaction tests
docs:
  doc/security.md, doc/architecture/{history,account-records,wire-contract}.md
  doc/adr/0040-...md, doc/adr/0018-records-on-the-wire.md
  backend/doc/architecture/api.md
  core/doc/architecture/{sync,document,storage}.md
```

# Task Checklist

Five phases. Each is one fresh execution agent; each ends with an entry
in `40-log.md` naming **what is done, what the next phase needs to know,
and the state of the done-gate commands for the stacks it touched** (a
phase that touched no backend code does not run `./gradlew test` and says
so). Every phase establishes its baseline before its first edit.

## Phase A — The cut in the document

1. `MapRecord` gains the cut: a shallow snapshot at its own frontier,
   the same bytes taken locally (the record replaces itself by its cut),
   and a rebuild that answers a checkpoint's bytes with a new record and
   the keys whose changes the checkpoint does not hold.
2. `MapRecord::import` refuses a checkpoint cut anywhere but where this
   record's history starts, with `BehindCut`; a blank record opens from
   any checkpoint. *Claim to prove*: a record rebuilt from a cut refuses
   a delta written before it, and merges one written after it.
3. *Claim to prove*: the rebuild keeps every change the cut does not
   hold, and undoes none that it does — a value this device never touched
   comes out of the rebuild as the cut has it.
4. `Labels`: the purge marker, `Purged` read from it whatever the entry
   says, every write path refusing a purged id, and the repair that
   writes `purged` back over a name found under a marked id. *Claims*: a
   rename concurrent with a purge leaves the label purged on both
   devices in both peer orders; the repair writes once.
5. *Claim to prove*: a cut record's bytes hold no name the state does not
   — shown against the same record uncut, where the name is found.
6. Gate for this phase: `cd core && cargo fmt --check`, `cd core && cargo
   clippy --all-targets -- -D warnings`, `cd core && cargo test`.

## Phase B — The server keeps one checkpoint

1. A pushed checkpoint may carry `cuts_history`; the compaction in that
   push keeps that record's new checkpoint alone and deletes its deltas
   at or below `pulled_through_seq` as before.
2. `cuts_history` on a delta is refused `cuts_history_unexpected`,
   per-record like every other shape refusal; a replayed push compacts
   nothing, as today.
3. *Claims to prove*: a cutting push leaves one checkpoint of that record
   and does not touch another record's; the refusal names the field; the
   account's storage figure falls by what was deleted (the way out of a
   full account still works, since the charge is measured by running the
   same statements).
4. Gate: `cd backend && ./gradlew test`.

## Phase C — The engine cuts and rebuilds

1. Migration 0004: `sync_records.cut_due`. The write that removes a name
   sets it in the transaction that stores the edit; the facade's
   `purge_label`, `rename_label` and `rename_device` are the callers.
2. Sealing a `cut_due` record in a sync that has pulled: drop its queued
   rows, seal a cut checkpoint, mark the outbox row `cuts_history`,
   replace the stored document by the cut, clear `cut_due` — one
   transaction. Without a pull, nothing changes but the edit going out as
   a delta.
3. `push` sends the flag; a `pulled_through_seq_behind_checkpoint` retry
   and the full-account fold both reseal a cut as a cut.
4. Applying a pulled row: a map record's `BehindCut` rebuilds it in the
   pull's transaction (drop its outbox and quarantine rows, versions at
   the checkpoint, `cut_due` when this device held changes the cut does
   not hold, due now when the replay wrote); a map record's delta refused
   `BehindCheckpoint` is dropped and marks the record `cut_due`.
5. `FakeServer` mirrors Phase B.
6. *Claims to prove, on the fake*: after a purge and one pass on each
   device, the server holds one checkpoint of the labels record and no
   delta of it, and neither device's stored document nor any of its
   outbox or quarantine rows holds the name; a device that renamed a
   label offline still has that rename after its rebuild, and a rename it
   never touched is not undone; a device rename and a label rename cut
   the same way; a delta that lost its history is dropped rather than
   quarantined, and the record is not frozen; the dropping device's own
   cut takes that row off the server; two devices purging different
   labels at once end with both purged and one checkpoint.
7. Gate: the three core commands.

## Phase D — The account's other copies

1. Republish merges **every** labels or devices record the settings do
   not point at, and deletes the record from the account once merged; a
   merge marks the adopted record `cut_due`.
2. A tombstone for such a record merges it into the adopted one before
   forgetting it.
3. `PRAGMA secure_delete = ON` on both storage backends.
4. *Claims to prove*: a losing labels record is gone from the server and
   from every device, with its entries in the adopted record; a device
   that wrote into a record it did not create keeps that write; a value
   overwritten in storage is not left in the database file.
5. Gate: the three core commands, and `cd core && wasm-pack build
   bindings/wasm --release --target web` for the storage change.

## Phase E — Docs, the decision, and live proof

1. `doc/security.md`: the residual is replaced by what now happens (the
   exact wording is below).
2. `doc/architecture/history.md`, `account-records.md`,
   `wire-contract.md`; `backend/doc/architecture/api.md`;
   `core/doc/architecture/sync.md`, `document.md`, `storage.md`.
3. ADR-0040: the sentence, the retention paragraph, rationale `r13`, the
   sentence in *Relations* that carries the change to ADR-0024, and a
   Revisions entry; ADR-0018: how the promise is kept, and a Revisions
   entry. `built` stays `partial` on both — no shell syncs through the
   core.
4. Live, against a stack of this branch: a label deleted for good on one
   device leaves no copy of its name in what the other device stores
   after a pass, and a device that renamed a label offline keeps the
   rename. Added to `live_convergence.rs`.
5. Gate: every command in *Definition of done*.

# The wording the docs get

Each sentence below replaces the one it names. Prose around it may be
reflowed; nothing else on those pages changes.

**`doc/security.md`** — the residual "A deleted label leaves a marker,
and its name stays in the record's history" and its paragraph become:

> **Deleting a label for good removes its name.** Purging a label
> replaces its entry by a bare `purged` marker, so notes referencing the
> id still resolve ([ADR-0018](adr/0018-records-on-the-wire.md)), and
> takes it off every note. The write also cuts the record's history: the
> checkpoint that follows carries the labels record's state and nothing
> behind it, its push deletes every older checkpoint and the deltas that
> checkpoint holds, and each device rebuilds its own copy from it
> ([`architecture/history.md`](architecture/history.md)). Renaming a
> label, and renaming a device, cut the same way. A host logging requests
> sees a checkpoint push marked `cuts_history` — that some record dropped
> its history, never which record or what it said; a dump sees nothing,
> because the flag is used by the push and stored nowhere.

**`doc/architecture/history.md`** — "An account record's checkpoint
carries its whole history: the maps are small." becomes:

> An account record's checkpoint carries its history back to the last
> cut: the maps are small, so all of it is kept until a write removes a
> name — deleting a label for good, renaming a label, renaming a device —
> and the checkpoint that follows such a write carries the state alone.

and the page gains a section, "A removed name leaves the account",
carrying: the push marked `cuts_history` and what the server then keeps;
every device rebuilding the record from the cut, keeping the changes the
cut does not hold; a delta written before the cut being dropped by its
receivers, its writer replaying it after its own rebuild, and the
receiver owing a cut so the row leaves the server; and the price, in one
sentence: *a device that pushed an edit concurrent with a cut and never
syncs again has nobody to replay it, which is what removing the history
costs.*

**`doc/architecture/account-records.md`** — "The losing record is
forgotten if it never left the device; one the server already holds stays
there, unread, rather than being deleted, since a third device may have
written into it." becomes:

> A device holding a record the settings do not point at merges its
> entries into the one they do and then deletes it from the account: its
> rows carry names, and a name the account removed may not survive in a
> record nobody reads. A tombstone for such a record is merged into the
> adopted record before it is forgotten, so a write another device made
> into it is not lost either.

and the Labels section gains, after "Deleting it for good turns the entry
into a bare `purged` marker…":

> **A purge is final.** The entry also gets a marker that nothing ever
> clears, so a rename another device made before it saw the purge cannot
> bring the label back: every device reads that id as purged whatever the
> entry says, and whichever device finds a name there writes the marker's
> state back. Deleting for good, renaming and renaming a device each cut
> the record's history, so the name that was there is in no row the
> account keeps ([`history.md`](history.md)).

**`doc/adr/0040-…md`** — "An account record is tiny, so its checkpoint
carries its whole history and it has no horizon; the horizon is a note's."
becomes:

> An account record is tiny, so its checkpoint carries its history rather
> than a horizon's worth of it — until a write removes a name. Deleting a
> label for good, renaming a label and renaming a device cut the record:
> the checkpoint that follows carries the state alone, its push is marked
> `cuts_history` so the server keeps it as that record's only checkpoint,
> and every device rebuilds the record from it, replaying the changes the
> cut does not hold. The horizon stays a note's.

its Retention section gains, after the sentence about the three newest
checkpoints:

> A checkpoint push marked `cuts_history` keeps that record's new
> checkpoint alone. It is how a name a user deleted leaves the account,
> and the server does it as blind as the rest: a flag beside `kind`, used
> by the push and stored nowhere.

its `rationale` gains:

```yaml
  - id: r13
    kind: logical
    claim: >-
      A name the user deleted for good may not stay readable in the
      record's history, and a CRDT cannot remove one change from one. So
      the history is cut: a checkpoint with nothing behind it, the older
      rows deleted with it, and every device rebuilt from it, replaying
      the changes the cut does not hold. A device further behind loses
      the edit it never had replayed, which is the same trade the horizon
      makes for a note.
```

its *Relations* paragraph, where it already refines ADR-0024 ("a delta
that never can be applied is what quarantine holds"), gains:

> — except a delta written before a cut of its record, which is let go
> rather than held: the device that wrote it still holds the history it
> was written against and replays it after its own rebuild, where
> quarantine would freeze the record on every other device for good.

and a Revisions entry, dated the day the work lands:

> - **2026-09-…** — An account record's history is cut by the write that
>   removes a name (`B037`): a checkpoint marked `cuts_history`, the
>   server keeping it as that record's only one, and every device
>   rebuilding from it (r13).

**`doc/adr/0018-…md`** — the "Deleting a label" section keeps its three
tiers; tier 2's sentence "the entry becomes `purged`: the name is gone
from the server, from every device and from history" gains how it is
kept:

> — the record's history is cut by that write
> ([ADR-0040](0040-notes-sync-as-encrypted-deltas-and-checkpoints.md)), so
> no stored row of it holds the name — and the purge is final: a marker
> nothing clears keeps a concurrent rename from bringing the label back.

with a Revisions entry naming `B037` and the same two facts.

**`doc/architecture/wire-contract.md`** and
**`backend/doc/architecture/api.md`**: `cuts_history` is listed beside
`kind` and `pulled_through_seq` as a boolean a checkpoint may carry,
refused `cuts_history_unexpected` on a delta, used by the push that
stores the checkpoint to keep it as the record's only one, and stored
nowhere.

**`core/doc/architecture/sync.md`**: "an account record's keeps its whole
history" in *What is built* becomes "an account record's keeps its
history back to the last cut"; the pass list gains what the seal and the
apply steps now do; a section describes the cut, the rebuild and the
dropped delta, with the SD above. **`document.md`**: the `MapRecord` sync
surface entries, and a trap for the two facts a reader would otherwise
rediscover — that Loro parks a shallow snapshot it cannot reach as
`pending` rather than refusing it (so the cut check is the crate's, not
Loro's), and that a rebuild driven by comparing values instead of changes
silently undoes another device's write. **`storage.md`**: the pragma and
why.

# Boundaries

- **A note's path is not touched.** `fork.rs`, `HORIZON_MILLIS`,
  `compact_idle_notes`, `LoroDocument::export_checkpoint_at`,
  `compact_to`, the copy, the notice and `refetch_due` keep their
  behaviour exactly. A note still never cuts and an account record still
  never forks.
- **`frontend/` is not touched.** The Dart client does not sync (F100);
  `git diff --stat frontend` is empty at the end.
- **No new dependency**, in any crate or in the backend. The rebuild is
  Loro's own API and `std`.
- **The server reads no payload.** `cuts_history` is a boolean beside
  `kind`; nothing on the server opens an envelope, and nothing new is
  stored on a row (ADR-0001, and ADR-0040's reason for not storing
  `pulled_through_seq`).
- **No timestamp is compared in an account record.** The rebuild's replay
  and the repair order writes by the CRDT and by what a change touched,
  never by `updated_at` — F098's boundary stands.
- **`recovery_kit_saved` and the settings pointers keep their
  false→true-only shape**; the purge marker is written the same way and
  nothing anywhere writes one false.
- **An id always resolves** (ADR-0018): no entry is ever removed from the
  labels map, marker or not.
- **Migration 0003 is not edited.** The column arrives as 0004.
- **`keepclone.sync.checkpoints-kept` keeps its default of 3** for every
  push that does not say `cuts_history`.

# Definition of done

```sh
cd core && cargo fmt --check                          # clean
cd core && cargo clippy --all-targets -- -D warnings  # clean
cd core && cargo test                                 # all green
cd backend && ./gradlew test                          # all green
cd core && wasm-pack build bindings/wasm --release --target web   # builds
cd core && KEEPCLONE_SERVER_URL=<own stack> cargo test -p keepclone-core \
    --test live_sync --test live_convergence -- --ignored   # all green
cairn adr check      # no findings
cairn arch check     # nothing beyond the "unused" notices already there
                     # at the branch's baseline, which the log records
roady task check     # no findings
```

Narrow lines, each one only this change can move:

```sh
grep -c cuts_history core/crates/keepclone-sync/src/wire.rs          # >= 1
grep -c cutsHistory backend/src/main/kotlin/com/keepclone/backend/\
sync/dto/SyncDtos.kt                                                  # >= 1
grep -c cut_due core/crates/keepclone-storage/src/migrations.rs       # >= 1
grep -rc "secure_delete" core/crates/keepclone-storage/src            # >= 1
grep -rn "its name stays in the record's history" doc/security.md     # nothing
grep -rn "whole history" doc/architecture/history.md \
    core/doc/architecture/sync.md core/doc/architecture/document.md   # nothing
grep -rn "stays there, unread" doc/architecture/account-records.md    # nothing
git diff --stat frontend                                             # empty
```

The live stack is one of this branch's own, not the shared one:
`WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up
--build -d`, taken down with `-v` on the same project name.

# Risks

- **Loro refuses or accepts a cut differently than read here.** The cut
  check is the crate's own (`decode_import_blob_meta`), because F098
  found Loro parks an unreachable shallow snapshot as `pending`. What
  would show it: Phase A's rebuild test passing while a delta written
  before the cut still imports.
- **A rebuild that runs on a checkpoint it should have merged** would
  reorder concurrent writes needlessly. What would show it: F098's
  existing account-record convergence tests, on the fake and live,
  changing which name survives.
- **The cut chases its own tail** if a device's own cut, echoed back,
  looks foreign to it. What would show it: a pass that pushes a
  checkpoint on every run with nothing edited; the engine tests count
  pushes.
- **A full account plus a cut**: the charge for a cutting push is
  measured by running the same statements, so it should be negative, but
  a bug there refuses the one push that frees the most room. What would
  show it: the backend's full-account tests with a cutting checkpoint.
