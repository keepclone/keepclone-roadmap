# T092 — Result

Branch `fix/T092-keep-typing-smooth-at-10000-notes`, cut from main's hash
7284e180, tip **4fcbb59feb2ceb15b2c064d423376048bc5e347f**. Committed under the lead's permission; the
lead took over the status commands and `roady task review` (not run here).

## Commit

Six commits on the branch; the main one carries the footer.

```text
64529f65 feat(sync): number each written record, and count pictures by query
94b60802 fix(notes): keep typing smooth in an account with 10,000 notes
         (footer: Closes T092)
ab3286b2 test(core): time the tick at 10,000 notes beside the keystroke
2b6b7324 doc(core): say what a view reads after a write, with the new figures
02e90e4c doc(core): state the view's costs as they are, and the join plans seen
         (review round 1: the page carries no before-figures)
4fcbb59feb2ceb15b2c064d423376048bc5e347f doc(core): give each join comment what the bundled SQLite did
         (review round 2: each CROSS JOIN comment gives what a plain JOIN
         cost a keystroke with the bundled SQLite)
```

## Summary

A keystroke in an account with 10,000 notes cost 103-155 ms, almost all
of it walks of every note: two open views rebuilt from all of them, and
the status walking them again for the picture count and the owed list.
Now:

- **Step 0011, `changed_records`**: triggers on `sync_records` number
  each record inside the write that inserts, rewrites, tombstones or
  deletes its row (as 0007's empty the index). The sync crate answers
  "the notes written after number n" through the index
  (`note_changes_since`) and lets rows go once no reader needs them.
- **A view re-places only what was written** since its number, plus the
  open notes from their sessions; it walks every note only for a non-note
  record (labels, settings), a moved picture standing, a first draw, a
  failed update or a numbering that went back. Cards left in place are
  shared, so the positional diff compares them by address.
- **The three status answers are queries**: the count over
  `note_index_addresses` joined to the held rows and `blob_contents`; the
  owed and refused lists read only the notes that may name such a
  picture and apply the same per-note rules as before. Misses come from
  `changed_records`, which names every held note without an entry.

Where to look: `application.rs` (`reproject`, `follow`,
`replace_written`, `Drawing::place`), `views.rs` (`View`, `Placed`),
`changed_records.rs` (the invariant in its module doc), `blobs.rs`
(`not_on_device`, `notes_maybe_naming_undelivered`), migration 0011.

## Acceptance Criteria

1. **Steady `Edit` at 10,000 under 16.7 ms, nothing owed and one picture
   owed** — `what_a_view_costs_at_scale`, release, host:

   ```yaml
   N = 10,000 (median of 5)   nothing owed     one picture owed   load
   before, 7284e180           107.2 / 103.5    145.9 / 135.5      1.2 / 2.3
   after, the tip             3.08             3.11               2.1
   after, an earlier run      4.04             3.93               2.2-4.1
   N = 1,000: before 8.3-11.6, after 0.74-0.98
   decodes per steady Edit: 0 before and after
   ```
   Output: scratchpad `T092-baseline-scale.txt`,
   `T092-base-scale-tick-2.txt`, `T092-after-scale-final.txt`,
   `T092-after-scale-3.txt`.

2. **The owed list, the refused list and the not-on-device count are
   queries; a test pins each to the per-note walk on a mixed account** —
   `attachments.rs`
   `the_status_answers_what_a_walk_of_every_note_answers`: an indexed
   note, one written since (its entry taken away before each answer),
   the open note, a trashed note, a deleted note, a tombstoned row with a
   left-behind entry, two notes naming one address, a misshapen address.
   Mutations: the count reading no miss apart (2 against 3), the count's
   query without the tombstone test (4 against 3), the lists without the
   open note (the owed list lacks it) — each fails it.

3. **An open view's cards and each `ViewChanged` range equal a full
   projection's** — `application_view_follows.rs` (8 tests) keeps nine
   views open (six orders over Notes, Archive, a label, the Trash) and
   after every command, and every step of a pass, compares each with a
   view opened afresh and each event's range with an independent
   positional scan: keystrokes and an undo under every order; pin,
   colour, archive, label on and off, trash, restore, a new note, a move,
   a delete for good; a label renamed, trashed, restored, purged; a
   picture attached and uploaded with its note closed; a pull of an
   edit, a new note and a delete; a fork's reset and copy; the trash's
   seven days passing. Mutations: no trash ageing, a non-note write
   ignored, a moved standing ignored, a gone note kept — each fails its
   test. `application_index.rs` `a_keystroke_reads_no_closed_note`:
   every closed entry made unreadable, two keystrokes with two views and
   the status decode no row; with every view walking (the base's
   behaviour) it decodes 3.

4. **A view whose update fails keeps its cards and is whole after the
   next success** — `a_view_whose_update_failed_is_whole_after_the_next_that_succeeds`:
   a closed row no decode reads fails the update (no event, cards kept);
   repaired, the next command draws every view as a fresh one, the colour
   written during the failure included. Mutation: a failed view keeps
   following from the newest number — fails (the colour never shows).
   A full disk: `changed_records.rs` `a_full_file_still_says_what_changed`
   (mutation: the read writes a row — fails with DiskFull).

5. **Gate clean; `application-api.md` has the new figures; `storage.md`
   lists 0011** — below; both pages updated.

## Changes

- `keepclone-storage/src/migrations.rs`: step 0011 (table, seeding of
  every record the index misses, three triggers). `tests/storage.rs`:
  rewind past 0011; `a_file_at_step_ten_numbers_what_the_index_misses`
  (also shows 0007's triggers still empty the index after 0011),
  `every_write_of_a_record_numbers_it_after_every_other`.
- `keepclone-sync/src/changed_records.rs` (new): `newest`,
  `note_changes_since`, `forget_through`, `misses`, and 4 tests.
- `note_index.rs`: `held_among` (notes by key, through the index, the
  existing `fill` unchanged); `open_naming` crate-visible.
- `blobs.rs`: `not_on_device` as a query; `notes_maybe_naming_undelivered`;
  the step-9 test rewinds past 0011. The transfer's walks are untouched.
- `engine.rs`: `note_changes_since`, `newest_change`,
  `forget_changes_through`, `notes_maybe_naming_undelivered`.
- `account/notes.rs`: `NoteChanges`, `note_changes_since`,
  `newest_change`, `forget_changes_through`, `listed`.
  `account/attachments.rs`: the two lists over the candidates.
- `application.rs`: `reproject` follows the numbers; `Reading`,
  `Drawing`; `project` stays the full walk; `OpenView` lets rows go after
  its walk. `views.rs`: `View` holds `Arc<Placed>` (key, trash stamp,
  card) and an id-to-key map; `Placed: Eq` by its card.
- `record.rs`: a comment that said a reprojection walks every note.
- `keystroke_over_a_session.rs`: `scale_arm` prints a `SyncPass` row
  (V6), and the doc line of `what_a_view_costs_at_scale`.
- Docs: `application-api.md` (the projection, the failure rule, the card
  diff trap's cost line, "What a reprojection costs", the refused and
  owed lists, the count trap, the record pass), `storage.md` (0011; the
  trap: the numbering, the status's reliance on it, and that a step
  emptying the index must number every note), `sync.md`,
  `slices/sync/sync.md`, `doc/toolbox.md` (the scale row names the tick).

## Tests

```yaml
cd core && cargo fmt --check:                    clean (T092-gate-fmt.txt)
cd core && cargo clippy --all-targets -D warnings: clean (T092-gate-clippy.txt)
cd core && cargo test --no-fail-fast:            1601 passed, 0 failed,
                                                 57 ignored (main: 1585, 57)
                                                 (T092-gate-test-tip.txt)
keystroke_over_a_session release row:            above (scale), and
  what_a_command_waits_behind_a_record_pass      T092-after-record.txt,
                                                 T092-base-record.txt
wasm-pack build bindings/wasm --release --target web: built (T092-wasm.txt)
node core/bindings/wasm/check/check.mjs --browser chromium:
                                                 passed: true, migratedTo 11
                                                 (T092-browser.txt)
cairn arch check:                                no findings
cairn adr check:                                 no findings
the model gate's three awk lines:                each printed nothing
```

Outputs are in the session scratchpad,
`/tmp/claude-1000/{keepclone}-agent1/48355f8a-3b6e-4d49-935b-c5a81e780aca/scratchpad/`.
No phone run (V8: optional).

The tick (V6, measured, not a criterion), `SyncPass` with the note open,
10,000 notes: 165 / 233 ms before (load 1.3-2.3), 53-65 ms after.
A first sync of 10,000 with two views: 12.5 s (longest step 283 ms)
before, 7.7-8.1 s (136 ms) after; with no view 8.1 s before, 7.4-8.5 s
after (load 1.4-5).

## Documentation

Updated as listed. Left alone: `T093`'s first-view figures (unchanged,
1.5 s at 10,000), the transfer's figures (its steps walk as before).

## Follow-up

- **To file (V6): pinning a note and the five-second sync still take
  34-65 ms at 10,000 notes.** After a list command and after a pass, the
  trash's next instant is read again by `oldest_trash_stamp`, a walk of
  every note (31-37 ms at 10,000); a person pinning or colouring a note,
  or typing through a tick, sees two to four frames of stall.
- Noticed: the status's ledger asks `owes_edits` by loading every owing
  record's full row from a scan of `sync_records`, about 2 ms at 10,000:
  what is left of a keystroke's 3 ms.
- Noticed: `T095`'s fourth option ("only the page's notes") is what each
  record step now does; `T095` is to be re-read (the lead's note).
