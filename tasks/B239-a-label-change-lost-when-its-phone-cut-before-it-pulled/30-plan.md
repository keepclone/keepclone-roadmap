# Plan — B239

Prepared 2026-10-18 under the v2.1 lead, from `main` at `dd3a1423`
(read in the main checkout; `agent1` was on another branch). Nobody was
there to ask, so every open question is closed by a default listed
below for the lead or the maintainer to veto. No ADR changes.

## Open to veto

| # | Default taken | Why | The other choice |
| --- | --- | --- | --- |
| V1 | **Probe first; if the path loses nothing, stop.** The probe tests stay as tests, the docs say why the change survives, and no code changes. | The loss is read from the code, never shown. Loro may keep a device's own last change above its cut's root (document.md, "A cut keeps every change a peer holds at the record's frontier"). | Build the fix without the probe: it may fix nothing. |
| V2 | **Keep the history a cut dropped until the server stores that cut.** The seal stores, beside the cut document, the document as it stood before the cut. A rebuild on another device's cut reads that history, with every change written since the cut, so it finds this device's change among the changes the cut lacks. | The rebuild is already right when it can see the change; only the history is missing. The device's document, its root, every import and every export stay as they are today. | (a) Cut the local document only when the server stores the cut: between the seal and the answer the stored root differs from the pushed one, and every row imported meanwhile meets the wrong root. (b) Replay from the outbox row: the row holds the same cut, nothing more. (c) Compare the cut's state with this device's: the trap "A rebuild that compares values silently undoes another device's write". (d) Store per-label "what I changed" at the seal: it puts the label model in the sync crate (ADR-0023) and still holds the old name. |
| V3 | **A removed name stays in the device's database until the server stores the cut** (normally the same pass; when the push fails, until a later pass stores it). `history.md` says so. | The server holds the old name until then too, so the device keeps no more than the account does (`history.md`, "A device keeps no more than the account does"). No ADR claim names the moment; `history.md` says "the database as the cut is written". | Keep today's moment and accept the loss: a purge on a phone can be undone, and a rename lost, with no trace. |
| V4 | **The copy is a nullable column on `sync_records`**, `uncut_document`, added by a new migration. It goes when the server stores a cutting row of the record, and with the record row when a rebuild, a fork or a delete rewrites it. | A reseal after a refusal, the full-account fold and a second cut each replace the cutting outbox row, and the copy must outlive them. One record has at most one cutting row queued. | A column on `sync_outbox`: it would have to be carried from row to row on every reseal. |
| V5 | **A second cut before the first is stored keeps one copy**: the existing copy, with the changes written since, stands for both. | The rebuild needs everything since the last version the server stored, not only since the newest cut. | A copy per cut. |
| V6 | **The fix is not label-specific.** It covers every cut the seal makes: a label's rename, trash, restore, a restoring create, a delete for good, a device rename, and the cuts the engine owes on its own. | All share the seal and the rebuild. | Labels only: leaves a device rename and the engine's own cuts to lose the same way. |
| V7 | **The window "A's push never reached the server, B cut first, A's next pass pulls" is in scope** and gets its own test. | It is the same loss through the same rebuild, and on a phone a push that fails after its pull is ordinary. | Only the in-pass retry: leaves the wider window open. |
| V8 | **Nothing new is shown to the person.** | The change survives, so there is nothing to tell. | — |

## Analysis

### What happens today (read at `dd3a1423`)

```yaml
core/crates/keepclone-sync/src/seal.rs:
  seal_as        :349-392  a cutting checkpoint: cut_of, then the record's
                           document = the cut bytes, cut_due = false, in
                           the seal's transaction
  cut_of         :442-457  decodes the record, cut() drops its queued
                           rows (:509-518) and cuts the document
  reseal_after_pull :229-269  after a refusal: drops the queued rows,
                           carries cut_due from a cutting row, seals one
  fold_queued_into_checkpoints :186-220  the same carry on a full account
core/crates/keepclone-sync/src/push.rs:
  answered_by_pulling :137-147, retry_behind_checkpoint :172-190
core/crates/keepclone-sync/src/apply.rs:
  import         :602-610  BehindCut on an account record -> RecordBehindCut
  open_and_import :464-473  -> rebuild::on_cut
  retire         :681-701  a stored row: delivered_version, checkpoint
                           bytes; reads and writes the partial `Delivery`
core/crates/keepclone-sync/src/rebuild.rs:
  on_cut         :29-57    decodes record.document, rebuild_on_cut,
                           forget_rows_of, rewrites the row from
                           RecordRow::new with the cut and the replay
core/crates/keepclone-sync/src/records.rs:
  rebuild_on_cut :164-188  MapRecord::rebuild, then replay
core/crates/keepclone-document/src/loro/map_record.rs:
  cut            :131-140  ShallowSnapshot(own frontiers), self replaced
  rebuild        :153-164  shared_version (:169-179) clamps each peer up
                           to this record's own root; keys_beyond
                           (:210-224) reads the changes beyond it
core/crates/keepclone-sync/src/store.rs:
  RecordRow :59-103, RECORD_COLUMNS :154, save_record :541,
  delivery :603, save_delivery :625, forget_rows_of :674,
  restart_log (~:1130) carries a queued cut back to cut_due
core/crates/keepclone-storage/src/migrations.rs: MIGRATIONS :10; the
  triggers on sync_records fire on `document` and `tombstoned` only
core/crates/keepclone-core/tests/application_label_race.rs: the races;
  `stored_bytes` and `holds` read a database file for a name
core/crates/keepclone-core/tests/support/two_devices.rs: `sync_as`
  drives a pass call by call; a call not polled is not yet answered
  (`application_record.rs` holds calls this way)
```

### Where the change is lost

After A's seal, A's document is a shallow snapshot rooted at A's own
frontier, and A's change sits in the state at that root. B's cut has
another root, so A rebuilds on it. `shared_version` clamps every peer up
to A's root, so `keys_beyond` reads only changes made after A's cut.
A's change is not among them. `forget_rows_of` then drops A's cutting
row, and nothing on A holds the change any more.

This holds unless Loro keeps A's own last change as history above the
root. The trap in `document.md` says a cut keeps the whole change an op
of the frontier belongs to, in the bytes. Whether `shallow_since_vv`
then starts before or after that change decides it. Nobody has tested
it, so the probe comes first (V1).

### Why a copy, and why it is safe

With the history from before the cut, the rebuild is the ordinary one
B235 already tests. It finds A's change among the changes beyond the
version A shares with B's cut, and the starting value for the label
merge at that version.

The copy is safe whatever B's cut holds. If A's cut did reach the server
and B rebuilt on it before cutting (an answer lost on the way back), B's
cut holds A's change. The shared version then covers it, and nothing is
replayed twice. The keys still come from changes, never from comparing
states.

## Implementation Strategy

1. **Probe** (checklist step 2). If the change survives, take V1's exit.
2. **The copy at the seal.** When `cut_of` cuts, it keeps the document
   as it stood before the cut in `uncut_document`. Where a copy already
   exists, the changes written since the last cut go into it first.
   They go as a delta from the cut's version, because
   `MapRecord::import` refuses a snapshot with another root (trap: "A
   map record's cut is refused by the crate, never by Loro").
3. **The rebuild reads it.** `rebuild::on_cut` builds the document it
   rebuilds from out of the copy plus the changes written since the cut,
   when there is a copy. Otherwise it reads `record.document`, as today.
   The rebuilt row starts without a copy.
4. **The copy goes** when the server stores a cutting row of the record,
   in `retire`'s transaction, without widening the `Delivery` read
   (a separate update is enough).
5. **Storage**: the column, its migration, `RecordRow`, the column
   list, `save_record`.
6. **Docs** (Files to Modify).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/seal.rs: cut_of keeps the copy (V2, V5);
  the module doc says so
core/crates/keepclone-sync/src/rebuild.rs: on_cut rebuilds from the copy
  and the changes since; module doc
core/crates/keepclone-sync/src/records.rs: only if a helper on
  RecordDocument is needed to join the copy and the changes since
core/crates/keepclone-sync/src/apply.rs: retire drops the copy when the
  stored row cuts
core/crates/keepclone-sync/src/store.rs: RecordRow.uncut_document, its
  column, the clearing update
core/crates/keepclone-storage/src/migrations.rs: one migration adding
  the column
core/crates/keepclone-core/tests/application_label_race.rs: module doc;
  the new race tests
core/crates/keepclone-core/tests/support/two_devices.rs: only if a
  helper to hold one device's push is shared
core/crates/keepclone-sync/tests/: a device-rename case, if it is
  better driven at the engine (executor's choice)
core/doc/architecture/sync.md: the sync_records column list (:95-110);
  "A write that cuts its record's history" (:1573) and its SD; a new
  trap under it, "A device's own unstored cut keeps the history it
  dropped", binding seal.rs and rebuild.rs
core/doc/architecture/storage.md: the migration list (:390-416)
doc/architecture/history.md: "A removed name leaves the account", its
  last paragraph: when the name leaves the database (V3)
doc/security.md: the "Removal is not instantaneous" passage (:217-226),
  only if it says when a name leaves the device
```

## Task Checklist

1. Check the assumptions below against the tree. A broken one is a log
   line.
2. Write the probe (claim P1) and run it before any other change. Log
   the outcome. If A's change survives in every case, keep the probe
   as tests, write why in `sync.md` beside "A write that cuts its
   record's history", and go to step 8.
3. Add the column, its migration and the `RecordRow` field.
4. Keep the copy at the seal (V2, V5).
5. Rebuild from the copy when there is one.
6. Drop the copy when a cutting row is stored.
7. Write the remaining tests (claims below).
8. Update the docs. Run the Definition of done.

### What the tests must prove

Each line is a claim; how to show it is the executor's choice. "Both
directions" means either device is the one whose push is held. "Both
peer orders" means either device writes as the lower peer. The race
file runs 20 times, since label ids are random.

- P1 (the probe): A renames "errands" to "chores" and B trashes it.
  A's pass pulls and seals, and A's push is held until B has synced to
  the end. Then A's push is answered (refused) and both settle. Both
  devices end with "chores" in the trash, in both directions and both
  peer orders. Before the fix this is the failing test, or it shows the
  path is safe (V1).
- A1: the same interleaving for a trash on A against a rename on B, and
  a restore on A against a cutting change on B, ends on ADR-0018's merge
  table on both devices.
- A2: A's rename, trash or restore survives when B's cut changed another
  label only.
- A3: a delete for good on A survives: the label stays deleted on both,
  and no note carries it.
- A4: a device rename on A survives a device rename on B in the same
  interleaving.
- A5: A's change survives when A's cut never reached the server, B's cut
  is stored, and A's next pass pulls it (V7).
- A6: once a cut is stored, the device's database holds no name the cut
  removed, so the copy is gone. This holds after A5's path too.
- A7: B235's races and every existing test keep their expectations.

## Boundaries

- **No wire or server change.** `wire.rs` and `backend/` stay as they
  are. The copy never leaves the device and is never sealed (ADR-0001:
  the server reads nothing new).
- **The rebuild's rule does not change.** `MapRecord::rebuild`,
  `shared_version`, `keys_beyond`, `values_at` and `Labels::replay` keep
  their behaviour. Keys come from changes, never from comparing states.
  The fix only changes which document the rebuild is handed.
- **The record's `document` keeps today's meaning and timing**: it is
  the cut from the seal on, its root is the pushed cut's root, and the
  echo of its own cut imports as a no-op. Nothing reads the copy except
  the rebuild and the next cut's seal. The triggers on `sync_records`
  stay keyed on `document` and `tombstoned`, so the copy wakes no reader.
- **The sync crate names no record's model** (ADR-0023). No
  `LabelEntry` in `keepclone-sync`; the three `awk` lines stay empty.
- **No ADR is edited.** The fix makes ADR-0018 r6 and ADR-0040 r13 true
  of this path. If a step needs an ADR's claim changed, stop and report.
- **Leave alone** the exit flush's hold (`Sealer::seal` :318-321), the
  let-go path (`WrittenBeforeCut`), `restart_log`'s carry, and the
  `Delivery` read's columns.
- **The core's messages, the binding and the shells do not change.**
  Leave `core/crates/keepclone-core/src/application/messages.rs`,
  `core/bindings/**`, `mobile/**` and `frontend/**` alone.
- **Notes do not cut**, so a note never gets a copy.
- **An existing test whose expectation moves is a finding**: log it with
  its output, never change it silently.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test -p keepclone-core --test application_label_race   # 20 runs
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
# the three awk lines of "awk … core/crates/keepclone-sync/src/*.rs"
cairn arch check
```

Not needed: the binding regeneration, `fvm flutter test`, a device, the
backend suite, and `cairn adr check` (no ADR is edited). Optional, on a
backend of your own: the `live_*` line, since `live_convergence` cuts
the labels record against a real server.

Assumptions about the tree, checked before the first edit:

- The seal stores the cut as the record's document in the transaction
  that queues the cutting row (`seal_as` :384-390), so A's document is
  already the cut when the retry's pull runs.
- At most one cutting row of a record is queued at a time: `cut()`, the
  reseal and the fold each drop the record's rows before sealing one.
- `rebuild::on_cut` is the only place a `BehindCut` on an account record
  is answered, and it rewrites the row from `RecordRow::new`.
- `retire` is the only place a stored row is retired, and the row tells
  whether it cut (`OutboxRow::cuts_history`).
- `RecordRow` is built only inside `keepclone-sync`, in its sources and
  its unit tests.
- A held call in the core's two-device tests is one not polled, as in
  `application_record.rs`, so B can sync to the end while A's push is out.

## Risks

- **The probe may show nothing is lost** (V1). Then the task ends with
  the tests and a paragraph, and that is a valid result.
- **Joining the copy and the changes since may be refused by Loro.** The
  changes since the cut are a delta from the cut's version, which the
  copy holds as its tip. If the import fails or leaves rows pending,
  P1 fails; report it rather than fall back to comparing states.
- **The copy holds the removed name for longer** (V3). A6 shows it goes
  once the cut is stored. A test that reads a device's file before its
  cut is stored would now find the name; that is a finding, not a test
  to loosen.
- **One more rebuild per lost race.** A, rebuilt with its change, owes a
  cut of its own, and B rebuilds once more. The race tests allow 10
  rounds.
- **A full account folds the cutting row into a new one** (`fold`). The
  copy is on the record, so the fold keeps it; a full-account case is
  not required, but a broken fold shows as A5 failing on a full account.
