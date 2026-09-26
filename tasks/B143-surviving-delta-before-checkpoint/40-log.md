# Log — B143

## Baseline at b4eb290 (branch point)

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean ("Finished `dev` profile")
cargo test:                               1214 passed, 0 failed, 46 ignored (79 result lines)
grep -rn pending_import core/crates core/doc doc:
  - migrations.rs:28 (0002's column)
  - store.rs:42, 76, 89, 105, 165, 228, 239, 256
  - apply.rs:343, 345
  - seal.rs:392
  - core/doc/architecture/sync.md:97
```

## Red at the base

Run with the new tests on the base code (`cargo test -p keepclone-sync
--test notes surviving_delta`, and `--test account_records surviv`):

```text
a_fresh_device_reads_a_note_whose_surviving_delta_sits_before_its_checkpoint
  panicked at notes.rs:497: left: ""  right: "list milk jam eggs"
a_device_holding_the_note_keeps_a_surviving_delta_it_read_before_the_checkpoint
  panicked at notes.rs:497: left: "list milk more eggs"  right: "list milk more eggs jam"
a_surviving_delta_and_its_checkpoint_on_two_pages_make_one_note
  panicked at notes.rs:497: left: ""  right: "list milk jam eggs"
two_surviving_deltas_from_two_devices_both_reach_a_fresh_device
  panicked at notes.rs:497: left: ""  right: "list milk jam eggs tea"
a_surviving_delta_read_before_the_process_ended_waits_for_the_next
  panicked at notes.rs:613: a blank note is listed
a_key_whose_delta_survives_the_settings_checkpoint_reaches_a_fresh_device
  panicked at account_records.rs:176: size  left: None  right: Some("large")
a_key_whose_delta_survives_the_settings_checkpoint_is_fetched_whole
  panicked at account_records.rs:176: size  left: None  right: Some("large")
```

`a_row_waiting_on_its_history_neither_checkpoints_nor_compacts_its_note`
(AC5) passes at the base, by design: `pending_import` already excluded
the seal and the compaction. It pins that the waiting table keeps both.

## Dead end: the stale device forked silently

The first shape of the second reproduction had the phone type ` more`
*before* the 99 days, and the stale device came out whole at the base.
It was behind the checkpoint's cut (` more` was history the horizon
dropped), so the checkpoint answered `BehindCut`, the note forked
without a copy (it owed nothing) and the refetch delivered the delta
into the reset note — the fork path the description says already
copes. The reproduction needs ` more` typed inside the horizon, so the
checkpoint carries it as updates: the 99-day advance moved into
`a_note_on_the_phone`, and the phone writes every row but its first as
a delta (`FirstRowOnly`), since `TailAsLargeAsCheckpoint` had made
` more` a checkpoint. `Device::with_policy` in `tests/support` became
generic over the policy for that.

## Mutations tried (each reverted)

```yaml
M1 skip the retry after an applied row (apply_pulled's Applied arm does nothing):
  fails all five surviving_delta tests, e.g. fresh device
  left: "list milk eggs" right: "list milk jam eggs"; the stale one
  left: "list milk more eggs"; both account-record tests (size: None)
M2a write the row from the document even when nothing applied
    (the early Waiting return disabled; the waiting row still kept):
  fails the four fresh-device tests (left: "", the residue parks the
  checkpoint; the killed one at "a blank note is listed"); the stale
  device passes, as expected: its row is unchanged by a no-op save
M2b keep nothing beside the document (no keep_waiting), the waiting
    import left to the row as before:
  fails all six, the second-device test included
  (left: "list milk more eggs" right: "list milk more eggs jam"), and
  the AC5 pin (rows 3 vs 4: with nothing waiting the note checkpoints)
M3 the waiting table not durable (CREATE TEMP TABLE sync_waiting):
  fails the killed-between-pages test: "no such table: sync_waiting"
  on the second engine
M4 a waiting row refused on retry stays waiting instead of being held:
  fails a_waiting_row_the_checkpoint_cannot_take_is_held_as_behind_it
  (quarantined: 0, expected 1)
```

The same-transaction property itself has no mutation a test can see.
Every write of `apply_pulled` goes through the `&Connection` the page's
transaction hands it (`pass.rs::apply_page`, `fetch.rs::fetch_records`),
so a waiting row committed apart from the cursor would need a second
transaction written on purpose, and telling the two apart needs a crash
between two commits, which neither the fake server nor `Storage`
injects. What the tests pin is the consequence: the row survives the
process that pulled it (M3), and a device that read only the delta
lists no note (D3).

## Implementation notes

- `open_and_import` answers a `Read`: `Applied`, `Waiting { applied }`,
  `Unapplied`, `LetGo` (a row a cut dropped), `Reset` (a fork or a
  rebuild took the record's other rows, waiting ones included). The
  retry after an applied row (`import_waiting`) sweeps the record's
  waiting rows oldest first until a sweep settles none, and stops at a
  `Reset` or at a row it holds.
- The quarantine retry: a released row that answers waiting moves to
  `sync_waiting`; a released row that applies imports the record's
  waiting rows; a record's chain is blocked when this row, or a waiting
  row the release retried, was held. The plan did not say what a
  quarantined row that waits should do; this keeps the quarantine's
  semantics (it only ever held rows that failed).
- A partly applied row (`applied && pending`) is saved and waits, as the
  Strategy says, and a checkpoint row's metadata (`has_checkpoint`, the
  sizes) is set only once it applies whole. No test drives a partly
  applied row: none of the fixtures produce one. The plan's claim "a
  stored row is never written from a document holding a pending
  import" therefore holds for a row of which nothing applied, and not
  for a partly applied one, which keeps its applied part by design.
- `SealedRow` (store.rs) is what the waiting table keeps and what a row
  is read again from; `keep_waiting` is `ON CONFLICT (seq) DO NOTHING`,
  since `bootstrap`'s fetch and the pull after it bring the same rows.

## Deviations from the plan

- `keepclone-storage/tests/storage.rs`: the migrated table list gains
  `sync_waiting` (the plan did not list the file; the test names every
  `sync_` table).
- `tests/support/mod.rs`: `Device::with_policy` generic over the policy.
- `keepclone-document/src/document.rs`: `ImportOutcome`'s doc comment
  says a local export leaves a pending import out. Comment only; no code
  or answer in the crate changed.
- One test beyond the plan's list:
  `a_waiting_row_the_checkpoint_cannot_take_is_held_as_behind_it`, for
  step 6's claim that a retried row refused becomes an ordinary hold.
- The account record's `records:fetch` variant refuses the pull after
  the fetch (`answer_only_the_next_pulls(0)`): the pull re-delivers both
  rows, and at the base the re-pulled delta then applies over the
  checkpoint, which would hide the fetch path's own loss.
- ADR-0040's Revisions entry names no task id, on the lead's
  instruction (the plan said to name the task).
- T084's row 5 is renamed
  `a_checkpoint_after_a_waiting_delta_in_the_same_blank_document_parks`;
  its assertions are unchanged.

## Rebase

Rebased onto 63f37ef (D022, docs only: ADR-0038 and a trap in sync.md
before "A checkpoint is sealed only in a sync that pulled") at the
coordinator's request. No conflict; the gate below ran on the rebased
tip.

## Gate at the rebased tip e66ac75

```text
cargo fmt --check                     clean
cargo clippy --all-targets -D warnings Finished `dev` profile ... (no warnings)
cargo test                            1224 passed, 0 failed, 46 ignored (79 result lines)
cargo test ... --test notes surviving_delta
                                      test result: ok. 5 passed; 0 failed; 27 filtered out
grep -rn pending_import ...           migrations.rs:28, migrations.rs:123 only
grep -rn sync_waiting migrations.rs   :115 CREATE TABLE sync_waiting, :122 its index
cairn context apply.rs                traps: A row waiting on its history is kept beside the document, never in it
cairn context loro/document.rs        traps: A local export leaves out an import still waiting
cairn adr check                       no findings
live_convergence (own stack :8097)    test result: ok. 18 passed; 0 failed
```

## Test support

- `FakeServer::answer_only_the_next_pulls(n)`: the pull after the next
  `n` finds the server unreachable, as does everything after it until
  `set_unreachable(false)`. The plan's fault knob; nothing the server
  serves changes.
