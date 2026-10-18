# Result — B239

## Commit

```
fix(sync): keep a label change when another phone's cut lands first

A phone that sealed its own cut and then lost the race to another
phone's cut rebuilt on the other cut from its own cut alone. Its change
sat at or below its cut's root, so the rebuild either did not replay it
or replayed it as a value the phone never changed. A rename, a trash, a
restore, a delete for good or a device name was lost on both phones.

The seal now keeps the record's document from before the cut until the
server stores a cut of it, and the rebuild reads that history joined to
what was written since.

Closes B239
```

Committed on `fix/B239-a-label-change-lost-when-its-phone-cut-before-it-pulled`
in agent2 as `894df817`, on `04eee9fc`, under the lead's permission.
The lead took over the status changes (`roady task start`,
`roady task review`) and the commit.

## Summary

The probe showed the loss is real, and why. After a cut, Loro keeps the
newest change above the root, so the rebuild finds it, but reads its
starting value at the root, where the state already holds it:
`Labels::replay` then treats the label as unchanged here and takes the
other cut's entry. Any key written before the newest change is below
the root and is not replayed at all.

The fix follows V2-V7 of the plan. The seal stores the document as it
stood before the cut in a new column, `sync_records.uncut_document`
(migration 0014). A second cut before the first is stored joins the old
copy to the changes since, and keeps that. `rebuild::on_cut` rebuilds
from the copy joined to the record's document, when there is a copy.
`retire` drops the copy when a cutting row is stored. The rebuild's rule,
the record's `document`, the wire and the server are unchanged.

Where to look: `seal.rs` `cut_of`/`uncut_of`, `rebuild.rs`
`held_history`, `records.rs` `joined_to`, `apply.rs` `retire`.

## Acceptance Criteria

The new tests are in `core/crates/keepclone-core/tests/application_label_race.rs`.
Each runs every case of `CASES`: either device as A (the device whose
cut is overtaken) and either device as the lower peer.

| Criterion | Evidence | On the base (89a03e26 sources, new tests) |
| --- | --- | --- |
| The interleaving (A pulls and seals, B cuts and pushes, A's push refused and retried) for a rename, a trash and a restore against a cutting change of the same label, both peer orders, either device as A | `a_change_whose_cut_another_device_overtakes_is_kept_on_both`, mode `BeforeItsPush`. The helper asserts the server refused A's checkpoint `pulled_through_seq_behind_checkpoint`. Arms: rename vs trash, trash vs rename, restore vs rename-and-trash | fails: `trashed(errands)` where `trashed(chores)` is due |
| Both phones end on ADR-0018's merge | same test, `agreed_list` asserts both lists equal and each note's chips; ends `trashed(chores)`, `trashed(chores)`, `active(chores)` (ADR-0018 table rows 1, 2, and the state/name rule for the third) | fails as above |
| A's change survives when B's cut changed another label only | `a_change_overtaken_by_a_cut_of_another_label_is_kept_on_both`: A renames, trashes or restores "errands", B renames "home" | fails: "errands" where "chores" is due |
| A delete for good and a device rename on A survive | `a_delete_for_good_overtaken_by_a_rename_stays_deleted_on_both` (label gone from both lists, no note carries it, both entries `Purged`); `a_device_named_while_another_device_names_itself_keeps_both_names` | both fail: purge — the note's label is back as "chores"; device — `device-a` is still "a phone" |
| A's change survives when A's cut never reached the server and A's next pass pulls B's cut | the same-label test runs every arm also in mode `AfterItsPushFailed` (A's push answered 503, B syncs, A's next pass pulls) | fails |
| Once the server stored a cut, no removed name is in the device's database | every arm of the same-label test, in both modes, asserts neither device's database file (with its `-wal`) spells "errands" and both spell "chores"; the purge test does the same for "errands" and "chores" | with the copy's drop in `retire` switched off, fails: "the laptop keeps errands" |
| (plan V5) A change kept through a second cut sealed while the first is unstored | `a_change_kept_through_a_second_unstored_cut_survives_the_overtaking`: A renames "errands", push 503; A renames "home", push 503; B trashes "errands" and syncs; both settle | under the reviewer's mutation (`uncut_of`'s `Some(kept)` arm answering `record.document.clone()`) fails: `trashed(errands)` where `trashed(chores)` is due |
| If the probe shows nothing is lost, stop | not taken: the probe failed on the base | — |
| fmt, clippy, test clean; the race file passes 20 runs | see Tests | — |

The first drafts of the purge and device tests passed on the base: a
single purge or device rename is the newest change of its cut, so Loro
keeps it above the root, and neither replay reads the starting value.
Both tests now write a second key after the one that matters, which is
what loses it on the base (`40-log.md`).

## Changes

```yaml
core/crates/keepclone-storage/src/migrations.rs: step 0014 adds
  sync_records.uncut_document
core/crates/keepclone-storage/tests/storage.rs: BEFORE_STEP_FOURTEEN in
  every rewinding test; the version pin moves to a new test of step 14,
  which also shows the column wakes no reader
core/crates/keepclone-sync/src/store.rs: RecordRow.uncut_document, its
  column in reads and save_record, drop_uncut_document; module doc
core/crates/keepclone-sync/src/seal.rs: cut_of keeps the copy (uncut_of:
  the document before the cut, or the old copy joined to the changes
  since); module doc
core/crates/keepclone-sync/src/records.rs: RecordDocument::joined_to;
  refuses an import that would wait
core/crates/keepclone-sync/src/rebuild.rs: on_cut rebuilds from
  held_history; module doc
core/crates/keepclone-sync/src/apply.rs: retire drops the copy when the
  stored row cuts
core/crates/keepclone-sync/src/blobs.rs: its step-9 unit test rewinds
  the new column too
core/crates/keepclone-core/tests/application_label_race.rs: the
  overtaken races and the file check; module doc
core/crates/keepclone-core/tests/support/two_devices.rs:
  shell_on_peer_at, which answers the database file's path
core/doc/architecture/sync.md: the column list; the SD of a cut; a new
  trap "A device's own unstored cut keeps the history it dropped"
  binding seal.rs, rebuild.rs and apply.rs
core/doc/architecture/storage.md: step 0014 in the migration list; the
  secure-delete trap says a name a cut removed stays until the cut is
  stored when its push fails, and points to history.md
doc/architecture/history.md: when a removed name leaves the device (V3)
```

## Tests

All from `core/`, on the final tree (`894df817`, rebased onto
`04eee9fc` with no conflict):

| Check | Result |
| --- | --- |
| `cargo fmt --check` | clean |
| `cargo clippy --all-targets -- -D warnings` | clean |
| `cargo test --no-fail-fast` | 116 test binaries, 2088 passed, 0 failed, 64 ignored |
| `cargo test -p keepclone-core --test application_label_race`, 20 runs | 20 × 14 passed, 0 failed (20–37 s a run) |
| `cargo build --target wasm32-unknown-unknown -p keepclone-wasm` | builds |
| the three `awk` lines over `keepclone-sync/src` (toolbox) | all empty |
| `cairn arch check` | no findings |

An earlier full run failed one test, `blobs::tests::a_file_at_step_nine_sends_its_owed_delete_and_holds_its_waiting_one`:
"duplicate column name: uncut_document". It rewinds the schema by hand;
it now drops the new column too (Changes).

Base evidence: the four new race tests run against the base sources
(89a03e26's `keepclone-sync/src` and `migrations.rs`, the new tests
kept) all fail, 9 passed / 4 failed; output quoted in Acceptance
Criteria. B235's races and every other existing test keep their
expectations; the only moved expectation is the schema version pin
(13 → 14).

Not run, as the plan allows: the live tests, the backend suite, the
binding regeneration, Flutter tests, a device.

## Documentation

- Updated: `sync.md` (trap, SD, column list), `storage.md` (migration
  list, and the secure-delete trap's one-pass window), `history.md` (when a name leaves the device's files, V3), the
  module docs of the files changed.
- Left alone: `doc/security.md`. Its "removal is not instantaneous"
  passage is about the server, and says nothing about when a name
  leaves the device. No ADR is edited.

## Follow-up

None filed. Folded in: `sync.md`'s trap now says a lost answer loses
the copy on the next pull (retire or rebuild), and only a cutting row
dropped from the outbox before that pull keeps it.

Noticed:

- The race file takes about 38 s now (9 s before); 20 runs take about
  13 minutes.
- Pre-existing, not fixed: `seal.rs` `superseding_base` drops a record's
  queued rows, a cutting row among them, when a row is refused for
  good, without carrying `cut_due` forward. The copy then stays until a
  later stored cut.
