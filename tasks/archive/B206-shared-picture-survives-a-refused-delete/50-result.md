# B206 — result

## Commit

Committed under the lead's passed-on permission, on
`fix/B206-shared-picture-survives-a-refused-delete` at `6f1391fb (rebased by the lead onto main 10a5fd34 as d44b4da1)`, on
main `6efa77af`:

```text
fix(sync): keep a picture a returning note names after another's delete

Two notes name one picture for a while on a device holding both halves
of another device's keep-the-copy. Deleted forever one after the other,
the first named nothing once deleted, so only the second's delete held
the picture's back: taken while the first was refused, it removed the
picture the first came back showing, and the account's marker kept it
gone.

A note deleted here now leaves a wait on every address it named, as a
row of its own (migration step 0010), and no delete of a waited address
is sent, whichever act owed it, until the note's own delete is answered.

Closes B206
```

Steps the lead's brief took over: the status changes (`roady task
start` and `roady task review` were not run), the commit (made here, as
the brief allows), and the store commit (this file and the log are left
uncommitted for the lead).

## Summary

A picture's delete waited on one note (`blob_deletes.waits_on`); now it
waits on every note deleted here that named it (`blob_delete_waits`,
one row per address and note). `blob_deletes` is the debt alone again.
`owed_deletes` sends a debt no wait names; a note's delete taken (or
the account deleting it) removes its waits; a note that comes back
removes its waits and the debt of every address it waited on; the free
keeps a pending address a wait names. Where to look first: `blobs.rs`
(`queue_deletes_of_note`, `owed_deletes`, `drop_deletes_waiting_on`)
and step 0010 in `migrations.rs`. V1-V7 were taken as written.

For B187 and B183, whose plans name `blob_deletes.waits_on` as B206's:
that column is gone; what a picture's delete waits on is the table
`blob_delete_waits (address, waits_on)`, read and written only in
`blobs.rs`.

## Acceptance Criteria

- **The keep's window across two devices** — `application_copies.rs`
  `a_note_kept_from_its_copy_returns_with_its_pictures_after_both_go`:
  the copy's push refused on the keeping device, the other device holds
  the note and the copy both naming the copy's two pictures (asserted),
  deletes both forever, the note first; afterwards the note's rows are
  all live, the copy's are one tombstone, no DELETE of either picture
  was sent, both are stored and not deleted, the note is in Notes on
  both devices naming both, and neither device misses a picture. **Red
  on the base** (a DELETE of a copy picture sent, `left: 1, right: 0`),
  green with the change.
- **Two notes, each delete order** — `deletes.rs`
  `a_shared_picture_stays_when_the_first_note_deleted_comes_back`
  (**the reproduction: red on the base**, "the delete went", green with
  the change) and `..._the_second_note_deleted_comes_back` (green on the
  base, a guard). Both taken:
  `a_shared_picture_is_deleted_once_after_both_notes_deletes_are_taken`
  — one DELETE of the picture, after the last record DELETE.
- **One write deleting both** —
  `one_write_deleting_both_keeps_the_shared_picture_if_the_first_returns`
  (red on the base) and `..._if_the_second_returns` (green on the base):
  two `delete_record`s in one `checked_write`.
- **The other note leaving meanwhile** —
  `a_shared_picture_stays_when_the_other_note_is_deleted_elsewhere_meanwhile`
  (its tombstone pulled while the first's delete is unanswered) and
  `..._the_other_note_drops_it_meanwhile` (an edit removing the
  picture): both red on the base. Also
  `a_note_taken_while_another_names_its_picture_holds_nothing_back`
  (no DELETE when the first is taken; the second's later removal is
  sent once, so no wait is left behind),
  `a_stop_before_the_refused_notes_fetch_keeps_the_shared_picture`
  (reopened over its file; red on the base), and
  `the_only_copy_of_a_shared_picture_is_kept_while_a_note_may_come_back`
  (the free keeps a never-uploaded picture while both, then one, wait;
  it is uploaded once the note is back; red on the base).
  `a_wait_alone_keeps_the_only_copy_of_a_picture_no_note_names`: the
  first note deleted here, the laptop's edit taking the never-uploaded
  picture off the second pulled, so only the wait keeps the bytes
  through the free. Every refused-note test runs one more pass before
  asserting that no DELETE went. Can-fail checks, each reverted: with
  `drop_deletes_waiting_on` keeping the debt, 9 tests fail (8 in
  `deletes.rs` and the keep-window test); with `kept_deletes` reading
  `blob_deletes` alone (V5), the wait-alone test fails ("freed while it
  waits").
- **A file at step 9** — `blobs.rs`
  `a_file_at_step_nine_sends_its_owed_delete_and_holds_its_waiting_one`:
  a database rewound to step 9 with one owed and one waiting row,
  migrated; `owed_deletes` answers the owed one alone, `kept_deletes`
  both, and once the note's delete is answered (`owe_deletes_waiting_on`)
  `owed_deletes` answers both. `storage.rs`
  `a_file_at_step_nine_moves_each_wait_to_a_row_of_its_own`: both debt
  rows stay, the wait is a row on the same note, the column is gone, and
  `LATEST_VERSION` is 10.
- **Docs** — `sync.md` ("A note's pictures wait for its delete", the
  SC diagram, the tables), `attachments.md` (the tables, the free, "A
  note deleted here owes its pictures' deletes", the pending row),
  `storage.md` (0009 and 0010 in the step list), `blobs.rs`'s module
  doc, and a new ADR-0014 Revisions entry. `cairn adr check` and
  `cairn arch check`: no findings.

## Changes

```yaml
core/crates/keepclone-storage/src/migrations.rs: step 0010 — the table
  blob_delete_waits with an index on waits_on, step 9's waits copied
  into it, blob_deletes.waits_on dropped
core/crates/keepclone-sync/src/blobs.rs: module doc; queue_delete no
  longer clears a wait; wait_on_note; owed_deletes and kept_deletes
  read the waits; owe_deletes_waiting_on removes the note's waits;
  drop_deletes_waiting_on removes the debt of its waited addresses and
  its waits; queue_deletes_of_note waits on every address a note
  deleted here names; a unit test of a file at step 9
core/crates/keepclone-sync/src/apply.rs: two doc comments
core/crates/keepclone-sync/tests/deletes.rs: "a picture two notes
  name", 12 tests
core/crates/keepclone-core/tests/application_copies.rs: the keep's
  window across two devices (it uses B124's `delete_forever` helper)
core/crates/keepclone-storage/tests/storage.rs: the step-10 rewind, the
  step-8 test counts the new table, the step-9 migration test
core/doc/architecture/sync.md: the tables, the SC diagram of a record's
  way out, "A note's pictures wait for its delete"
core/doc/architecture/attachments.md: the blob tables, the free, "A
  note deleted here owes its pictures' deletes", the pending row
core/doc/architecture/storage.md: steps 0009 and 0010 in the step list
doc/adr/0014-attachments-as-content-addressed-blobs.md: a new Revisions
  entry (V7); the earlier 2026-10-07 entry is unchanged
```

## Tests

```yaml
core:     cargo fmt --check clean; cargo clippy --all-targets -D
          warnings clean; cargo test --no-fail-fast 1539 passed,
          0 failed, 55 ignored (on 6efa77af)
repeated: deletes.rs and application_copies.rs, 20 runs each, all green;
          deletes.rs again with the wait-alone test, 20 runs, all green
existing: B182's deletes.rs, application_delete_race.rs,
          application_copies.rs and attachments tests unchanged and green
not run:  the wasm build and the browser check the plan's Definition of
          done lists (the lead's brief names the three core lines and
          the two cairn checks); no live check, no Flutter, no bindings:
          no wire, message or binding change
```

## Documentation

Updated as listed. Left alone: ADR-0014's decisions, its 2026-10-07
(B182) entry and its front matter (`revised` already lists the date);
ADR-0013 (Boundaries); `pass.rs`, `fetch.rs` and `checked.rs`, whose doc
comments name no column and still read true.

## Follow-up

- **The lead names ADR-0014's new Revisions entry for the maintainer at
  the accept.**
- Open, as the plan's Risks say: a third device holding the note's keep
  row unapplied (in its quarantine) applies the copy's tombstone and
  owes the address; not investigated here.
