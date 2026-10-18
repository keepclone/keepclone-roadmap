# Result — B235

```yaml
branch: fix/B235-label-trashed-and-renamed-keeps-the-typed-name
base:   488d77c4
tip:    e104ed8bd5ca9e90b5addb358a1f2a05abcba426
```

## Commit

Three commits on the task branch (the lead passed on the permission):
`6f19ee8b`, the change; `42f6836f`, the `doc/security.md` fold-in
(`doc(labels): say where a rename made without the purge reaches the
server`); `e104ed8b`, review round 1 (`fix(sync): hold a label's cut
back from an exit flush that has not pulled`). The first carries the
footer:

```text
fix(labels): keep the typed name when a label is renamed on one phone and trashed on another

A rename cut the labels record and a trash went as a delta, so the two
met in the map's merge: one whole entry won, the old name in the trash
in three sync orders of four and the delete undone in the fourth,
chosen by peer numbers nobody sees.

A trash, a restore and a create that brings a trashed label back now
cut the record too, so the device that syncs later always rebuilds on
the other's cut. The rebuild hands the labels view the entry this
device started from, and the view merges a label's name and state one
by one against it. Loro cannot fork a cut record at a version, so the
starting value is read from a copy checked out there.

ADR-0018 and ADR-0040 are revised on RFC016 and RFC024 (option a).

Closes B235
```

## What the maintainer reads

Two decision records are revised, on the maintainer's RFC024 option a:

- **ADR-0018** (records on the wire), revision 2026-10-18: where a
  rebuild meets a label, its name and its state merge one by one against
  the entry the device started from. A rename against a trash ends in
  the trash under the typed name, in every sync order; whether a label
  ends active or trashed never depends on sync order or peer number;
  which of two typed names survives a rename race follows the later
  sync. New claims r6 (your preference) and r7 (why it needs three
  values), two rejected alternatives (the two-value merge, RFC024's
  option b), a table of the merges in "The labels record".
- **ADR-0040** (deltas and checkpoints), revision 2026-10-18: a label's
  trash, its restore and a create that brings it back out of the trash
  cut the labels record, though they remove no name (new claim r14).
  "Every record is a document" now lists the writes that cut under their
  two reasons.

No other ADR changed. `cairn adr check`: no findings.

## Summary

```yaml
document crate:
  MapRecord::rebuild: also answers `started_from`, the value at the newest
    version both records share, read from a fork checked out there
  Labels::replay: takes `started_from`; for a label active or trashed on
    all three sides, state and name each come from the side that changed it
sync crate:
  records::replay: passes `started_from` on to the labels view alone
  merge_into (adopted record): passes none, so entries are written whole
  write_records_removing_a_name -> write_records_cutting (V6)
  Sealer::seal: an exit flush that may not seal a checkpoint seals
    nothing of a record owing a cut; it stays owing, cut_due, and the
    next pass that pulls sends it as the cut (the lead's decision in
    review round 1, open to veto)
core crate:
  trash_label, restore_label: cut; create_label cuts when it restored
  the Write enum is gone; every edit through `cut_labels` cuts
```

Where to look first: `merged` in
`core/crates/keepclone-document/src/account/labels.rs` and `values_at` in
`core/crates/keepclone-document/src/loro/map_record.rs`.

Steps the lead's brief took over: the status changes (no `roady task
start` or `roady task review` was run), and the commit in this
repository and in the store.

## Acceptance Criteria

Every mutation below was run against the finished change, its output
read from a file, and reverted (`git diff` shows none of them left).

**1. All four cases of T039's race end with "chores" under Deleted
labels on both, and a restore brings "chores" back active on both.**
`a_rename_and_a_trash_of_one_label_at_once_end_trashed_as_typed`
(`application_label_race.rs`), four cases, passes 20 runs of 20. It
asserts the list on both devices, the note's chips on both, the "told"
rule, then a restore and the list again.
- Mutation: the trash written as a delta (no cut). Fails in the case
  `laptop_syncs_first: false, laptop_peer: 1` with
  `left: [... name: "errands", trashed: true ...]`,
  `right: [... name: "chores", trashed: true ...]`.
- Mutation: `merged` returns this device's whole entry (the rule off).
  Fails in the first case with the same `errands` against `chores`.
- Document level: `a_rename_against_a_trash_ends_trashed_under_the_typed_name_either_way`
  (both directions, both peer orders, on a record cut before). Fails
  under the rule-off mutation with `left: Some(Active { name: "chores" })`,
  `right: Some(Trashed { name: "chores" })`.
- When each device leaves the app right after its write:
  `a_rename_and_a_trash_each_flushed_on_leaving_end_trashed_as_typed`
  (Background then Foreground after the rename and after the trash, so
  an exit flush runs without a pull of its own; four cases times both
  directions; 20 of 20 runs). Mutation: the flush seals a cut-owing
  record as a delta, as before round 1 (`record.cut_due` taken out of
  the hold in `Sealer::seal`). Red:
  `(Case { laptop_syncs_first: true, laptop_peer: 1, phone_peer: 2 },
  true): the trash, as typed`, `left: [... name: "errands", trashed: true
  ...]`, `right: [... name: "chores", trashed: true ...]`. The rest of
  the race file stayed green under it.

**2. A restore, by its button or by creating its name, against a rename
on the other phone ends active under the typed name on both, whatever
the peer numbers.**
`a_label_restored_while_another_device_renamed_it_ends_active_as_typed`:
the phone trashes and syncs alone, brings the label back and syncs alone,
while the laptop renamed it offline; four cases times two ways back;
20 of 20 runs. `a_restore_here_against_a_rename_in_the_cut_ends_active_under_the_name`
at document level.
- Mutation: the restore written as a delta. Fails with
  `left: [... name: "errands", trashed: false ...]`,
  `right: [... name: "chores", trashed: false ...]`.
- Mutation: the restoring create not cutting. Fails the same way.
- `a_create_cuts_the_labels_record_only_when_it_brings_a_label_back`
  shows which creates cut: a new label leaves a delta as the newest row,
  a trash and a restoring create leave one checkpoint alone. It fails
  when the restoring create does not cut (`left: [Some("checkpoint"),
  Some("delta")]`), when every create cuts (`left: Some(Some("checkpoint"))`,
  `right: Some(Some("delta"))`), and when the trash does not cut
  (`left: [Some("checkpoint"), Some("checkpoint")]`).

**3. A phone's own rename-then-delete, or its own restore, survives
another phone's unrelated change.**
`a_rename_then_a_trash_made_here_survives_a_cut_of_another_label` and
`a_restore_made_here_survives_a_cut_of_another_label` (document crate,
both peer orders, records cut before). The cut comes from a rename of
another label.
- Mutation: the starting value read at this record's tip instead of the
  shared version. Both fail, with
  `a_rebuild_keeps_a_rename_made_before_the_cut_and_undoes_no_other`,
  the rename race, the rename-against-trash test, and D1
  (`a_rebuild_answers_what_this_device_held_where_it_last_agreed`, which
  checks the value at the root of a record cut before, above that root,
  and none for a key written since).
- V4: `a_trash_and_a_restore_here_against_a_trash_in_the_cut_end_trashed`
  fails under the rule-off mutation (`left: Some(Active { name:
  "errands" })`, `right: Some(Trashed { name: "errands" })`).
- Through the shell, four cases each, 20 of 20 runs:
  `a_rename_then_a_trash_against_a_rename_ends_trashed_as_typed_last`
  (plan row 4: trashed, named by the device that synced later — "tasks"
  when the laptop syncs first, "chores" otherwise) and
  `a_trash_then_a_restore_against_a_trash_ends_trashed` (V4, the
  trash-and-restore device on either side of the rebuild).
- A purge stays final: `a_purged_label_stays_purged_when_a_rename_and_trash_is_replayed`.
  Mutation: the replay writes past `Labels::write`'s guard. Fails with
  `left: Some(Text("trashed:chores"))`, `right: Some(Text("purged"))`.

**4. A rename against a rename, and a rename against a delete for good,
behave as before.**
`a_label_renamed_on_two_devices_at_once_reads_one_typed_name_on_both`,
`a_delete_for_good_wins_over_a_rename_made_at_once_on_every_device` and
`a_label_trashed_while_another_device_puts_it_on_a_note_stays_on_it`
are unchanged and pass 20 of 20. `a_rename_against_a_rename_ends_on_the_rebuilding_devices_name`
(document) pins the later sync's name. The adopted-record merge (V5):
`a_replay_with_nothing_started_from_writes_each_entry_whole`.

**5. The phone whose list moved is still told.** Every race test runs
each pass through `told_pass`, which fails a pass that moved the list
without a `LabelsChanged`, and `assert_told_where_it_lost`. The two
`application_sync.rs` tests that pin what a pulled label trash says pass
unchanged.

**6. Records and docs.** ADR-0018 and ADR-0040 revised (above);
`account-records.md` "Labels", `history.md` (what a checkpoint holds,
"A removed name leaves the account"), `security.md`, and the core's
`sync.md`, `document.md` (new trap) and `application-api.md` say the
rule. After review round 1 they also say that an exit flush holds a
record owing a cut back (ADR-0018 "The labels record" and its revision,
ADR-0040 r14 and "Every record is a document", `account-records.md`,
`history.md`, `application-api.md`, `sync.md` "A write that cuts its
record's history" and its summary lines, `security.md`'s rename
sentence). `cairn adr check`: `no findings`.

**7. The gates are clean** (Tests, below).

## Changes

```yaml
core/crates/keepclone-document/src/loro/map_record.rs:
  Rebuild.started_from; rebuild splits into shared_version, keys_beyond,
  values_at (fork + checkout, since fork_at refuses a cut record)
core/crates/keepclone-document/src/account/labels.rs:
  replay(replayed, started_from, at); merged and parts; trash, restore
  and create say the caller cuts
core/crates/keepclone-sync/src/records.rs: replay takes started_from
core/crates/keepclone-sync/src/account_records.rs: merge passes none
core/crates/keepclone-sync/src/{engine,checked}.rs: write_records_cutting,
  `cutting`; the engine's doc says both reasons a write cuts
core/crates/keepclone-sync/src/seal.rs: the exit flush holds a record
  owing a cut back; module and function docs say so
core/crates/keepclone-sync/src/{rebuild,store}.rs,
core/crates/keepclone-storage/src/migrations.rs: comments that gave a
  removed name as the only reason for a cut
core/crates/keepclone-core/src/account/labels.rs: trash, restore and a
  restoring create cut; Write removed, edit_labels -> cut_labels
core/crates/keepclone-document/tests/{map_record,account_records}.rs:
  D1-D7 (8 new tests), two call sites through a helper
core/crates/keepclone-sync/tests/{keystrokes,account_records,peer}.rs:
  the renamed method
core/crates/keepclone-core/tests/application_label_race.rs: module doc,
  the T039 test pinned and renamed, five new tests (the restore race,
  the create cut, the flush race, rename-then-trash against rename,
  trash-then-restore against trash)
doc/adr/0018-..., doc/adr/0040-..., doc/adr/README.md (0040's row)
doc/architecture/account-records.md, history.md, doc/security.md
core/doc/architecture/sync.md, document.md, application-api.md
```

## Tests

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test --no-fail-fast:
  base 488d77c4:  2002 passed, 0 failed, 63 ignored
  6f19ee8b:       2013 passed, 0 failed, 63 ignored (11 new tests)
  tip e104ed8b:   2016 passed, 0 failed, 63 ignored (14 new tests)
application_label_race, 20 runs at e104ed8b: 20 of 20 ok (9 passed each)
cargo build --target wasm32-unknown-unknown -p keepclone-wasm: builds
the three awk lines over keepclone-sync/src: no output
grep LabelEntry in keepclone-sync/src:      none
cairn arch check:                           no findings
cairn adr check:                            no findings
both cairn checks again at 42f6836f and e104ed8b: no findings
fmt, clippy, wasm build, awk lines again at e104ed8b: clean
```

Not run, as the plan says: binding regeneration, `fvm flutter test`, a
device, the backend suite. The optional `live_*` run against a backend of
my own was not made.

No existing test's expectation moved.

## Documentation

Updated: listed under Changes.

Fold-ins:

- doc/security.md: the rename sentence made true of a cutting rename.
- Two lines over 80 characters wrapped (`labels.rs` replay doc,
  `document.md` trap), and `seal.rs`'s module doc rewrapped.

## Follow-up

- Not built here, as V8 says: telling the person which name a race
  dropped (RFC016 names it a task of its own).
- Stays open, filed as `B239`: a device that sealed its own cut before
  pulling another's holds its change below its root, and loses its
  rename, trash or restore. The race tests did not hit it.

Tip after the rebases onto 08e5928e and 0901209e: f435e901 (the same four commits; suites, wasm build and cairn checks rerun green by the lead).
