# Plan — B117

## Analysis

What one tick does to the open note at c8c60b3, read from the code and
confirmed by the preparation's measurement (`40-log.md`):

```yaml
SyncPass (Application::pass)
  engine pass: seal_open_records -> seal_owed -> Sealer::seal_as
    decodes the open row (RecordDocument::from_local) to export the
    owed delta                                    seal.rs  seal_as
  Account::refresh_after -> refresh_open_notes -> refresh_open_note
    engine.read_note decodes the open row, export_delta against the
    session, session.import (nothing), engine.write_note
      -> merge_edit: kept copy taken, import applies nothing,
         early return WITHOUT keeping it: the slot is now empty
                                                  account/notes.rs:464
                                                  engine.rs  merge_edit
  reproject: the open note from its session, every other note decoded
  restate -> not_on_device: no copy in the slot, so the open row is
    decoded, and every other note
TransferPass (Application::transfer)
  transfer_steps: free_unnamed, addresses_notes_name,
    addresses_by_note_recency: three walks, each decoding every note
    row, the open one included                    transfer.rs, blobs.rs
  transferred: reproject (every closed note) and restate (every note,
    the open row again) whatever moved            application/sync.rs
first Edit: merge_edit finds the slot empty and decodes the open row
```

Eight decodes of the open row a tick (0.3-0.7 ms each early, 2.7-3.3 ms
late), 7N of the closed notes. `merge_edit`'s early return is right to
drop the copy for a delta that may sit pending inside the document; the
refresh reaches it only because it writes when nothing arrived.

The measured candidate (scaffolding, `40-log.md`) took the tick at
N = 20 from 32 -> 53 ms (early -> late) to 22 ms flat, the open note's
decodes from 8 to 0 and the closed notes' from 7N to 4N. What is left
is T055's (the checkpoint and the first write after it, ~11 ms) and
T027's (4N closed-note decodes, ~9 ms).

## Implementation Strategy

Four changes, all readers of what already exists; no schema, no cache,
no message.

1. **The refresh skips an open note the kept copy still describes.**
   Before `refresh_open_note` reads the row, it asks the engine whether
   the row is present, not tombstoned, and byte for byte the row the
   kept copy was decoded from, and whether no reset waits for the note
   (`unapplied_resets`). All three: nothing arrived for it, so nothing
   is read, imported or written, and the copy stays in the slot.
   Anything else runs the path as it is. The engine answers the
   question (a new `SyncEngine` method reading the row and comparing
   with `KeptDocuments`, no decode); the account decides.
2. **The seal reads the kept copy when it describes the row.**
   `Sealer` is handed the engine's `KeptDocuments` from `seal_owed`
   only (the fold and the reseal keep decoding); `seal_as` exports from
   the copy, in place, when the copy describes the row and the seal
   does not cut. A cutting seal rewrites the row from a document it
   mutates, so it keeps decoding its own.
3. **The transfer pass reads the notes once.** Inside the free's
   transaction one walk collects, per note, what it names and its
   `updated_at`, reading the note the kept copy describes from the
   copy; the free forgets by that read, and the uploads and the
   download order use it. The free still cannot be handed a set from
   outside its transaction: the walk is done by the free function
   itself and returned to the caller (`attachments.md`, "The free
   reads the notes inside the transaction that forgets the rows",
   keeps holding).
4. **A transfer that left the undelivered pictures as they were does
   not rebuild the views.** A card's only input a transfer can move is
   the undelivered set (`cards.rs`, `delivery_of`); a transfer writes
   no note and no label. `Application::transfer` reads
   `undelivered_attachments` before and after and runs `reproject` only
   when they differ. `changed_notes`, the arrivals and the restate run
   as today.

**A figure to count with.** `SyncEngine::note_rows_decoded()`, and
`Account::note_rows_decoded()` over it (as `notes_read_after_pulls`
is): every decode of a stored note row the engine makes, whoever asks —
a read, a merge, a seal, a blob walk. Every note-row decode in
`keepclone-sync` goes through one crate-private function that bumps it.
`documents_decoded` keeps its meaning and its asserts.

**Rejected on the way:**

- *Skip the pass's reproject and restate when the pass changed
  nothing.* Their cost is the closed notes' decode (T027's term, the
  same a keystroke pays), and "nothing changed" has no single source:
  a pass repairs account records, compacts, and moves the clock the
  trash view ages by. A row-keyed answer to it is T027's index.
- *A per-note decoded-card cache (B109's option c).* It is T027's
  index under another name; doing it here is the change T027 would
  redo.
- *Keep the copy in `merge_edit` when an import applies nothing.* The
  early return exists for a delta left pending in the document; telling
  "nothing" from "pending" there is a change to every writer's path.
  The refresh not writing when nothing arrived is enough for the tick.
  Filed as a finding for the other no-op writes.
- *The shell not sending a pass while a keystroke is in flight.* The
  core owns the rule (`application/sync.rs` module comment).
- *A TRUNCATE -> PASSIVE checkpoint to spare the first write.* T055's,
  and `storage.md` says why TRUNCATE.

## Files to Modify

```yaml
core/crates/keepclone-sync/src/engine.rs:
  the kept-copy question for the refresh; note_rows_decoded and the
  one decode function; KeptDocuments read in place for the seal
core/crates/keepclone-sync/src/seal.rs:
  Sealer carries the copy from seal_owed; seal_as reads it when it
  describes the row and the seal does not cut
core/crates/keepclone-sync/src/blobs.rs:
  the one walk (kept-copy aware, per note: addresses and updated_at),
  the free forgetting by it and returning it; every note decode through
  the counting function
core/crates/keepclone-sync/src/transfer.rs:
  transfer_steps uses the one walk; download_missing takes its order
core/crates/keepclone-core/src/account/notes.rs:
  refresh_open_note's skip
core/crates/keepclone-core/src/account.rs:
  Account::note_rows_decoded
core/crates/keepclone-core/src/application/sync.rs:
  transfer: reproject only when the undelivered set moved
core/crates/keepclone-core/tests/application_sync.rs: the counted tick
core/crates/keepclone-core/tests/account_sync.rs:     the refresh cases
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  the guard and the ignored tick measurement
core/crates/keepclone-sync/tests/attachments.rs:      the one walk
core/doc/architecture/sync.md:            the kept copy's readers
core/doc/architecture/application-api.md: "A seal never touches the
  live session" (the copy is not the session); a trap on the tick
core/doc/architecture/attachments.md:     the free's trap, one walk
doc/toolbox.md:                           the measurement's row
```

## Task Checklist

1. Baseline at the branch point: the core gate's three lines, recorded
   in `40-log.md` with the counts.
2. `note_rows_decoded` and the counting decode function; every note-row
   decode in `keepclone-sync` through it. `cargo test` unchanged.
3. The counted tick test (Tests, T1) and the transfer tests (T2, T3),
   written first; they fail at the baseline with the figures `40-log.md`
   predicts (T1: 8 decodes of the open row).
4. Change 1 (the refresh skip). Change 2 (the seal). Change 3 (one
   walk). Change 4 (the transfer's reproject). T1-T3 green; every
   mutation below run and its failure recorded.
5. The guard (T7) and the ignored measurement; run the measurement in
   release and record before and after beside the preparation's table.
6. The docs; the gate.

## Tests

Claims to prove; the test design is the executor's. Each names the
mutation that must turn it red.

```yaml
T1  a tick with nothing to move and the keystroke after it decode the
    open note's row zero times — through the application, a device
    holding only the open note, typed into once before the tick
    (note_rows_decoded across SyncPass, TransferPass, Edit)
    red at c8c60b3 (8); mutations: the refresh reading the row, the
    refresh writing the session back, the seal decoding its own, the
    walk decoding the open row — each red on its own
T2  a transfer pass decodes each closed note row once (Account level,
    after a pull to the end so the download order is read)
    red at c8c60b3 (3 each); mutation: the download order read by a
    walk of its own
T3  a transfer that moves no picture rebuilds no view, and one that
    uploads a picture still raises its card's ViewChanged
    red at c8c60b3 for the first; mutation: reproject unconditional
    (counted: more decodes than the walk and the count), reproject never
    (the upload's ViewChanged missing)
T4  a pull that changed an open note still reaches its session after a
    keystroke refilled the kept copy; a note deleted elsewhere while
    open is still closed by the refresh; B089's and B093's reset and
    failure cases pass unchanged
    mutations: the skip without the byte compare, the skip without the
    tombstone condition — each must turn an existing or a new test red;
    if the tombstone mutation turns nothing red, the log says why (a
    deletion that removes the row) rather than adding a test that
    cannot fail
T5  a seal from the kept copy sends what a seal from the row sends: an
    open note typed into converges on a second device across passes; a
    record owing a cut while open is sealed as a cut
    mutation: the cutting seal reading the copy
T6  the uploads, the downloads (their order: the most recently updated
    note's first) and the free answer what the transfer tests pin,
    unchanged
T7  the guard: B109's one-note setup in memory at the account level,
    a tick (sync_pass + transfer_pass) every 33 keystrokes over 1,650;
    the median of ticks 44-48 costs at most twice the median of ticks
    1-5. Red at c8c60b3 is required: the log records the base ratio and
    the debug runtime; if the base ratio is under 2 or the run takes
    more than 20 s in debug, the guard is #[ignore]d with that reason
    and T1 carries the gate
```

## Boundaries

- **`merge_edit` is not touched**, its early return included: the
  refresh stops reaching it with nothing to write; the other no-op
  writes are a finding, not this task.
- **The seal never reads the session**, and a cutting seal decodes its
  own document from the row. The copy is read in place — never taken,
  kept or written into — as `not_on_device` reads it.
- **The skip is decided by the row's bytes**, never by
  `take_received_records`: a quarantine retry, a keyring retry, a fetch
  and a cut write rows no received set names. `strip_purged_after_pull`
  keeps its own scope and its own read of the received records.
- **`free_unnamed`'s property stays inexpressible**: nothing outside the
  free's transaction hands it a set.
- **The pass's `reproject`, `changed_notes`, `announce_labels`,
  `raise_notices` and `restate` stay unconditional**, and the transfer's
  `changed_notes`, arrivals and `restate` too. Only the transfer's
  `reproject` becomes conditional.
- **Not here:** the checkpoint and its mode (`storage`, T055), any
  cache or index of closed notes (T027), the restate's walks (T027,
  T040), a reopened session (B118), `messages.rs`, the bindings,
  `mobile/`, `frontend/`, `keepclone-storage`, the schema.

## Definition of done

```sh
cd core && cargo fmt --check                             # clean
cd core && cargo clippy --all-targets -- -D warnings     # clean
cd core && cargo test                                    # all green; T1-T6
                                                         # new, T7 per its rule
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1                                     # ran; before/after
                                                         # in 40-log.md
grep -n "fn note_rows_decoded" core/crates/keepclone-sync/src/engine.rs \
    core/crates/keepclone-core/src/account.rs            # both present
git diff --stat c8c60b3 -- core/crates/keepclone-core/src/application/messages.rs \
    core/bindings core/crates/keepclone-storage mobile frontend   # empty
cairn context core/crates/keepclone-core/src/account/notes.rs     # lists the
                                                         # new tick trap
```

The target (`10-description.md`) is read off the measurement's N = 20
arm: a tick without the checkpoint under 16.7 ms, the first keystroke
at most twice a steady one, late within 1.3x early. Missed, the log
names the term in the way.

## Risks

- **The skip's soundness rests on one invariant**: every write of a
  note a session holds open merges that session's document, so a row
  the copy describes holds nothing the session lacks. True of every
  writer today (`edit_note`, `apply_to_note`, the strip, the copy
  review, the refresh); a future writer of an open note from another
  document would break it silently. The trap says so; T4's mutation is
  what shows it.
- **A load-bound host.** The preparation's runs saw bursts that doubled
  an arm; the measurement is read with a +-30% band and the gate's
  claims are counted, not timed, except T7, which carries its own rule.
- **The phone.** The shape is Loro's and should hold; the milliseconds
  will not. A check on the S23 (typing through two minutes of ticks in
  a 200-line note, no hitch every five seconds) belongs in the
  maintainer's device batch and is not this gate.
