# Result — B186

## Commit

Committed on `fix/B186-damaged-settings-stop-sync` as 82006e5f, one
commit on main's ee640e40 (written on cec38c62, rebased without a
conflict, review round 1 folded in), with the maintainer's permission
the lead passed on:

```text
fix(sync): keep notes, edits and sync working when settings cannot be read

A settings record whose stored bytes no longer decode refused every
reader: the list, the editor, every edit and every pass, and nothing
ever replaced it, so the phone stayed stuck until its data was cleared.
Its reads now answer as for a missing record, a write of it is still
refused, and each pass sets it aside and fetches the account's copy in
its place. Settings changed here and not yet synced are lost, and the
person's log says so once.

Closes B186
```

Steps the lead took over (skill "Under a lead"): `roady task start`,
`roady task review` and the store commit are the lead's; this file and
`40-log.md` are written but not committed.

## Summary

Three parts, all in the sync crate but the log line.

- **One read that falls back.** `fetch.rs` `readable_settings` answers a
  settings document that does not decode as no record. Every settings
  reader goes through it: `cadence_millis`, `stored_settings` (pass
  step 6 and a tombstone's merge), `SyncEngine::read_map` and
  `CheckedWrite::map` for the settings id. The facade reaches the
  settings only through those two, so its readers (`settings_record`,
  `labels_in`, `copies.rs` `labels_of`) changed not at all. Only the
  decode is caught (`MapRecord::from_local(..).ok()`); `store::record`'s
  error propagates, and a row stored under the settings id as a note
  (or a type this build does not know) answers `TypeMismatch`, as
  `read_map` did before, and is never set aside.
- **Writes keep decoding.** `merge_edit` is untouched, so a settings
  write, and a label or device write that writes the settings with it,
  is refused, and nothing lands on the bytes.
- **Set aside, then replaced.** `pass.rs` `first_step` calls
  `set_aside_settings_if_unreadable` after the stopped check, in every
  sync and exit flush: one transaction sets `refetch_due`, clears
  `due_at`, drops outbox/held/waiting rows (`forget_rows_of`), keeps the
  bytes. `apply.rs` leaves a pulled row of the set-aside record to the
  fetch (counted as received). `fetch.rs` `fetched` forgets the record
  in its transaction before the fetched rows apply
  (`replace_set_aside_settings`), so they apply onto nothing; with no
  row, the record stays forgotten. `mark_fetched` is unchanged.
- **The log line.** The engine keeps a flag in memory
  (`take_settings_set_aside`, as `take_reset_records`); the
  application says one error line ahead of the pass's ending, from
  `after_record_step` and from the lifecycle flush
  (`application/pass_log.rs` `settings_set_aside`). The opening's pass
  (`Account::bootstrap`, one call) reports no step, so a set-aside there
  is said with the next record pass's first step; the line therefore
  says what happened, not when the repair lands:
  "Notes sync: this device's copy of the account's settings could not
  be read; it was set aside to be fetched again from the account, and
  settings changed here that had not synced are lost".

ADR-0024 is kept as plan row 9 says: the catch is the decode of the
stored settings document only, nothing is held, and the unapplied
pulled row is owed by the stored `refetch_due`. No SIGNAL.

## Acceptance Criteria

Every test named below is in
`core/crates/keepclone-core/tests/application_unreadable_settings.rs`
unless it says `fetch::tests` (the sync crate's `src/fetch.rs`). All 11
application tests fail on cec38c62 (each refused with "a local record
could not be read or exported"), and pass on the branch, 20 runs of 20.
Each was also run against a mutation of the code it guards; every
mutation turned it red, and was reverted (`git diff` empty after).

| # | Mutation | Test red, and how |
|---|---|---|
| M1 | `read_map` without the settings branch | `an_unreadable_settings_record_reads_as_the_defaults_and_hides_no_note`: `Command::Settings` refused |
| M2 | `cadence_millis` decodes the stored document first, `?` | `a_note_edit_with_the_settings_unreadable_is_sealed_on_the_hosts_cadence`: `SetPinned` refused |
| M3 | `merge_edit`'s `decoded` falls back to a blank document | `a_settings_write_is_refused_and_nothing_writes_over_the_unreadable_record`: cadence write answered `Done` |
| M4 | `apply_pulled` never leaves the row to the fetch | `a_settings_row_pulled_while_unreadable_lands_in_the_replacement`: pass refused (also claims 5, 9b) |
| M5 | the fetch never forgets the set-aside record | `one_pass_brings_back_the_settings_labels_and_device_names`: cadence 5, not 45 (also claims 4, 6, 7, 9b, 10) |
| M6 | set-aside writes a blank map instead of owing the fetch (change ids reused) | `settings_changed_after_the_replacement_reach_the_other_device_and_back`: the other device reads 30, not 45 — it dropped the write's reused ids |
| M7 | the fetch keeps the damaged record and clears `refetch_due` | `with_no_settings_row_on_the_account_the_next_write_makes_the_record`: the write refused |
| M8 | set-aside keeps the queued rows | `a_settings_row_sealed_and_unsent_before_the_damage_is_never_sent`: the flush pushed the row |
| M9 | set-aside in the sync only, not the flush | both `an_exit_flush_*` tests: flush refused |
| M10 | flag set on every pass while set aside / never said | `the_log_says_once_that_the_settings_are_replaced_and_names_nothing_held`: 3 lines / 0 lines |
| M11 | `readable_settings` swallows the storage error | `fetch::tests::a_storage_error_reading_the_settings_is_not_read_as_no_record` |
| M12 | `readable_settings` without its type check | `fetch::tests::a_note_stored_under_the_settings_id_is_still_a_type_mismatch`: no `TypeMismatch` |

Per criterion:

1. **Defaults, list, edit on the host's cadence, pass `Completed` and
   pushed.** Claim 1 test: `Command::Settings` answers the host's 5 s and
   `recovery_kit_saved: false` over an account that chose 30 s and saved
   its kit; a view windows both notes, no label on a card; `OpenNote`
   and `Note` answer. Claim 2 test: `SetPinned` accepted; a pass at
   cadence − 1 ms ends `Completed` and sends nothing of the note; a pass
   at the cadence ends `Completed` and the server holds one more row.
   (`CreateNote` could not show the cadence: a created note is closed,
   and closing makes it due now.)
2. **Nothing writes over it.** Claim 3 test: a cadence write and a
   `CreateLabel` (which writes the settings pointer) are refused, and the
   stored bytes read beside the device are unchanged after the writes
   and after a pass that could not reach the server. Claim 4 test: a
   pulled settings row is not applied onto the bytes (M4 shows the
   import would refuse the pass). Claim 8 test: a settings row sealed
   and queued before the damage is not sent, by a flush that pushes
   without pulling, nor by the next sync; the server holds no settings
   row and the status queues 0. `fetch::tests::settings_bytes_that_do_not_decode_read_as_no_record`:
   the set-aside keeps the bytes, sets `refetch_due`, clears `due_at`,
   and answers `false` the second time.
3. **Replaced from the account.** Claim 5 test (account level): after
   one pass the damaged device reads cadence 45, labels Groceries and
   Work, and both device names, as the other device left them. Claim 6
   test: a cadence set here after the replacement reaches the other
   device, and one set there comes back (M6 is the reuse case). Claim 7
   test: with no settings row on the account the pass ends `Completed`,
   the settings read the defaults, the next write is accepted and
   reaches the other device. Claim 9: the flush that skips its pull ends
   `Completed`, sends the note and not the settings edit; the flush that
   pulls (61 days on) ends `Completed` and reads the other device's 45.
4. **A storage fault still refuses.** `fetch::tests::a_storage_error_reading_the_settings_is_not_read_as_no_record`:
   over a database without the records table, `readable_settings` and
   the set-aside both answer `SyncError::Storage`. By reading:
   `readable_settings` and `set_aside_unreadable_settings` read the row
   with `store::record(..)?`; only `MapRecord::from_local` is turned
   into `None`/"unreadable". The type mismatch still propagates too:
   `fetch::tests::a_note_stored_under_the_settings_id_is_still_a_type_mismatch`
   answers `TypeMismatch` and sets nothing aside (M12).
5. **The log says it once, with no content.** Claim 10 test: two passes
   offline then two reachable give exactly one error-level line; it
   names the settings and carries neither the label marker, the
   server's address, the token nor the settings id; after the
   replacement the label reads again.
6. **Docs.** `git diff cec38c62 -- core/doc doc/architecture/account-records.md`:
   `core/doc/architecture/sync.md` — the pass diagram's step 0, step 4
   and step 5, the cadence paragraph, and a new section with a trap
   block, "An unreadable settings record is set aside and fetched
   again"; `doc/architecture/account-records.md` — a Settings paragraph,
   "A copy this device cannot read costs it the settings, never the
   notes"; `core/doc/architecture/application-api.md` — "The log's
   lines" names the one line that is no ending and the opening's case,
   and the test index lists the new file.

## Changes

```yaml
core/crates/keepclone-sync/src:
  fetch.rs:   readable_settings (the one read), stored_settings over it,
              is_set_aside, set_aside_unreadable_settings and the engine
              step calling it, take_settings_set_aside,
              replace_set_aside_settings in fetched, is_map_row; three
              unit tests
  pass.rs:    first_step sets the record aside after the stopped check;
              module doc (step 5, the set-aside paragraph)
  apply.rs:   apply_pulled leaves a set-aside settings row to the fetch
  engine.rs:  read_map and cadence_millis through the fallback; the
              settings_set_aside flag
  checked.rs: CheckedWrite::map through the fallback for the settings id
  store.rs:   docs of refetch_due and records_to_refetch
core/crates/keepclone-core/src:
  account.rs:              take_settings_set_aside
  application/pass_log.rs: the line's words
  application/sync.rs:     SyncState::say_settings_set_aside; the flush says it
  application/record.rs:   say_if_settings_set_aside, called first in
                           after_record_step
core/crates/keepclone-core/tests/application_unreadable_settings.rs: new
core/doc/architecture/sync.md, core/doc/architecture/application-api.md,
doc/architecture/account-records.md
```

Nothing under `mobile/`, `backend/` or `application/messages.rs`; no
migration; `fork.rs`, `rebuild.rs`, `status.rs` and the status ladder
untouched.

## Tests

```yaml
cd core && cargo fmt --check:                         clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:
  base cec38c62: 1922 passed, 0 failed, 62 ignored
  branch on cec38c62: 1935 passed, 0 failed, 62 ignored   # +11 application, +2 unit
  branch on ee640e40, tip 82006e5f: 1936 passed, 0 failed, 62 ignored
    # +11 application, +3 unit
the three awk checks of doc/toolbox.md over keepclone-sync/src: empty
new application tests, 20 runs:  20 of 20 "11 passed"
```

No live test, no device, no stack.

## Documentation

Updated as listed under criterion 6. Left alone: ADR-0024 (row 9: its
letter holds), `mobile/` docs (no shell change), `doc/architecture/sync-loop.md`
(the holds are unchanged; a set-aside is no hold).

## Follow-up

- The labels and devices records fail the same way; filed before
  execution as B233 (row 10). Nothing more found to file.

## Noticed

- `set_keyring` retries the quarantine outside any pass: a held
  settings row met on damaged bytes before the first pass still refuses
  that call. After the first pass the set-aside has dropped such rows.
