# T112 result

## Commit

Committed on `refactor/T112-typed-note-meta` in the agent2 checkout (the lead's brief gave permission), tip `53de9053`, three commits on `4574eefc` (rebased from `b7fe18d6` without conflicts):

```text
112fb4ca test(notes): pin down what each register write stores
883912d0 refactor(notes): give a note's pin, place, dates and copy origin types   (Closes T112)
53de9053 doc(notes): say a note's fields are typed and a broken note is held   (with the golden path check's fix)
```

Steps the lead's brief took over: no `roady task start` / `roady task review`, no store commit; the lead commits the store.

## Summary

A note's registers were a map from `MetaKey` to a loose `MetaValue`. Each is now a field of `Note` with its own type: `pinned`, `archived`, `show_checkboxes: bool`, `colour: Option<String>`, `rank: Rank`, `created_at: Timestamp`, `trashed_at: Option<Timestamp>`, `copy: Option<CopyOrigin>`. `MetaKey` and `MetaValue` live only in the private `src/loro/registers.rs`, which applies one rule per field on every read and answers `BrokenNote` (field and rule, never the value) for a stored value that breaks it. Writes are `FieldWrite` variants. `Rank` holds only a rank every other can be minted against. `LoroDocument::new(peer, at, rank)` is the one constructor of a note; it writes the creation date and rank outside undo. The sync crate holds a pulled note that breaks its types as `malformed-payload` in `apply.rs`'s import and in `fork.rs`'s reset behind the horizon. The unranked branches (views, move, B085's run, the two `.ok()`s) are gone. The facade refuses a shell's colour over 64 bytes as `Internal`. The copy's registers are `copy_of` and `copy_cause`.

Where to look first: `keepclone-document/src/loro/registers.rs` (the rules and their unit tests), `document.rs` (the trait), `editor/text.rs` `write_field`/`reads_as` (V1), `keepclone-sync/src/apply.rs` and `fork.rs` (the holds), `keepclone-core/src/account/notes.rs` (Placing, create_note), `application/notes.rs` `set_colour`.

## Acceptance Criteria

- **`Note` has no `meta` field; `MetaKey`/`MetaValue` private to the Loro adapter.** `grep -rn "MetaKey\|MetaValue" core --include=*.rs` → 45 hits, all in `keepclone-document/src/loro/registers.rs`, where both are non-`pub` enums. At `b7fe18d6` the same grep hits ~25 files across all three crates.
- **Writes name the field with a value of its type; no test writes a broken register through the API.** The only write is `Document::write_field(FieldWrite)`; `FieldWrite::Rank` takes a `Rank`, `TrashedAt` an `Option<Timestamp>`, so `Rank -> Bool(true)` no longer compiles. Raw map writes (`map.insert`, `get_map(META)`) appear only in `registers.rs` and its `#[cfg(test)]` module, plus the adapter's own `meta_map()`. The broken notes in `keepclone-sync/tests/holds.rs` are built from `LoroDocument::blank` (no rank, no creation date), not by writing a broken register (V4).
- **`rank: Rank` and `created_at: Timestamp` required; every creating path supplies both; unranked branches gone.** Required fields in `model.rs`; `create_note` and the two copies in `fork.rs` rank with `Rank::before_all` and propagate its error; a copy inherits `created_at` (`deleted_elsewhere` from the checkpoint, `behind_horizon` from the device's own note). `Neighbour::Unplaced`, `place_among_unplaced`, `unplaced_run`, `rank_in` and `Axis::Rank(Option<String>)` are gone. Tests: `a_new_note_leads_the_manual_order` (core), the sync crate's copy assertions (`copy.rank < note.rank`), `register_writes.rs` and `notes.rs`'s baseline for `create_note` (all three ops in the creating change).
- **At the edge, per field.** `registers.rs` unit tests cover every row of the rules table: each broken case is broken (absent/empty/`Gn`/`n1`/`na`/non-text rank; non-integer `created_at`/`trashed_at`; non-bool flags incl. `Null` and a container; half a copy origin, non-text, unknown cause), each absent case reads as the table says, and `a_broken_read_names_the_field_and_the_rule_and_never_the_value`. At the sync crate: `a_pulled_note_that_breaks_its_types_is_held_and_never_stored` (held `malformed-payload`, the later row `behind-a-held-version`, no note stored) and `a_broken_checkpoint_of_a_note_behind_the_horizon_is_held_and_forks_nothing` (held, no notice, the note unchanged). Both were checked by mutation: with the check removed each fails (log). Colour: `any_colour_text_reads_back_verbatim`, `a_colour_absent_or_not_text_reads_as_default_and_is_never_broken`, `content.rs` `a_copys_colour_is_written_verbatim_whatever_it_says`, and core `a_colour_another_device_wrote_is_kept_verbatim_whatever_its_length` (100+ bytes, non-hex, pulled; this last one passes at the base too: it guards that the limit stays at the facade).
- **Colour over 64 bytes refused, messages and binding unchanged.** `application_act_on_notes.rs`: `a_colour_over_64_bytes_is_refused_and_writes_nothing` (`Failure::Internal`, the message naming length and limit, no view change, card colour still `None`), `a_colour_over_64_bytes_in_a_batch_is_refused_for_each_note`, `a_colour_of_exactly_64_bytes_is_stored_as_written`. At the base the first two would answer `Done` and store the colour. `git diff b7fe18d6 -- core/crates/keepclone-core/src/application/messages.rs core/bindings mobile` is empty; `cargo build -p keepclone-flutter` builds.
- **Records and docs.** ADR-0039 revision drafted (below); ADR-0015 `built_note` loses the "Every note has a rank" part (README row matched to `cairn adr list --table`); ADR-0040 body says `copy_of`, dated entry, `revised:`. ADR-0033 untouched. `core/doc/architecture/document.md` lists the fields and the per-field table; `application-api.md`'s paragraph on notes nobody placed is gone, its twins half kept in the twins paragraph. `cairn adr check` and `cairn arch check`: no findings.
- **`forked_from` appears nowhere outside `frontend/`, dated revision entries and dated design notes.** `grep -rln forked_from` (md, rs, yml, dart, txt) → `frontend/**`, `doc/design-notes/2026-09-07-crdt-assessment.md`, `doc/adr/0027-fork-detection-and-resolution.md`. Every 0027 hit is below its `## Revisions` heading (line 244).
- **The `cd core` gates are clean.** See Tests.

## Changes

```yaml
keepclone-document:
  src/model.rs:          Note's typed fields; CopyOrigin, CopyCause (const name), FieldWrite, NoteField, BrokenRule, BrokenNote; plaintext_of/is_empty_of
  src/rank.rs:           Rank (between, before_all, parse; serde through parse); RankError::Empty; rank_before_all(&str) gone
  src/document.rs:       one read per field, note() -> Result, check(), is_trashed() -> Result, write_field; DocumentError::Broken
  src/loro/registers.rs: new, private: MetaKey, MetaValue, the rules, the writes, per-field unit tests
  src/loro/document.rs:  trait impl over registers; new(peer, at, rank)
  src/editor*.rs:        write_field with typed skips (V1); Body::read -> Result; write_content's fields typed
  src/session.rs:        note() -> Result; write_field; write_trash_stamp(Option<Timestamp>)
  src/copy.rs:           mark_as_copy(document, CopyOrigin, Rank)
keepclone-sync:
  src/apply.rs, records.rs: the hold after import (RecordDocument::breaks_its_types)
  src/fork.rs:           the check on the reset; Rank::before_all without .ok(); CopyCause; cause strings spelled by CopyCause (V14)
  src/checked.rs:        read_note(note_id, read) in place of note_meta
  src/error.rs:          From<BrokenNote>
  tests/holds.rs:        the two hold claims
keepclone-core:
  src/lib.rs:            MetaKey/MetaValue off the root; FieldWrite, Rank, CopyOrigin, CopyCause via document_api
  src/account/notes.rs:  NoteOperation::WriteField, NoteWrite::Field, create_note, note_trashed_at, write_note_field, Placing over Rank without the unplaced run; baseline tests
  src/application*.rs:   typed writes; set_colour and COLOUR_LIMIT_BYTES; views over typed fields
playground/src/lib.rs:   seed through new(peer, at, rank); "fields" JSON; note() -> Result
tests:                   churn across the three crates; register_writes.rs (baseline); fixtures respelled and re-minted (log)
docs:                    ADR-0039, ADR-0015, ADR-0040, ADR README row; document.md, application-api.md, sync.md, records.md, sync-loop.md, three slice files, toolbox.md's second awk line
```

## Tests

```yaml
cargo fmt --check:                                   clean
cargo clippy --all-targets -- -D warnings:           clean
cargo test --no-fail-fast:                           2164 passed, 0 failed, 64 ignored at 53de9053 on 4574eefc (before the rebase: 2135 on b7fe18d6, whose own count was 2105, 0, 64)
random-id tests repeated after the rebase:           268 passed, 0 failed
three awk lines (doc/toolbox.md):                    all print nothing
cargo build -p keepclone-flutter:                    ok
cargo build --target wasm32-unknown-unknown -p keepclone-wasm:   ok
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings:  clean
wasm-pack test --node crates/keepclone-document --test text_changes:  11 passed
wasm-pack build playground --release --target web --out-dir www/pkg:  ok
node core/playground/driver/scenarios.mjs:           15 of 15 passed, no error lines
live suites (own stack keepclone-t112, maintenance cron */2 s, removed with down -v):
  live_account 6/6, live_attachments 4/4, live_session 2/2, live_sync 5/5,
  live_convergence 19/20: a_label_deleted_for_good_leaves_no_copy_of_its_name
  fails (Completed != Unreachable at :494), red on main already (T123), not fixed here
```

The baseline claims: `account/notes.rs` tests and `register_writes.rs` compare `operations_since` lines with literals captured at `b7fe18d6` (commit `bbda37a4`, green there). After the change they pass unchanged except the differences each names: `copy_of` where the capture had the old name; an unpin/unarchive of a never-pinned note stores nothing (V1); keep-the-copy's-content writes `pinned: false` where the capture removed the register.

## Documentation

Updated: ADR-0039 (r23, the fields section, model block, two alternatives, 2026-10-19 revision), ADR-0015 `built_note`, ADR-0040 (body, `revised:`, one-line entry), `doc/adr/README.md` row 0015, `core/doc/architecture/document.md`, `application-api.md`, `sync.md` (the hold, the fork diagram, the rename), `doc/architecture/records.md`, `sync-loop.md`, `core/doc/slices/{document,sync,application}`, `doc/toolbox.md`.

`mobile/tool/golden_path_check.py` (the lead widened `mobile/**` for this one script, since it reads the core's JSON): `check_content` and `check_trashed` read the note index entry's `pinned` (a bool every entry carries), `rank` (a non-empty string) and `trashed_at` (Unix seconds, or null while the note is not in the trash), as `Note`'s serde shape spells them (`model.rs`, no `serde` attributes on `Note`; `Rank` serialises into its string). `meta_value` is gone; a failure message shows those three fields (`note_fields`). The docstrings at the top and in `note_entry` name the keys. **Not run against a device**: the emulator is held by another task, and the maintainer's next device batch runs it. The script has no test harness, so it was checked by `python3 -I -m py_compile` and by a scratch unit (`T112-golden-unit.py`, not committed) that loads the script, stubs `require`, `step`, `ok` and `read_index_entry`, and drives `check_content` and `check_trashed` over entries in the typed JSON shape: pinned/ranked/live, unpinned, trashed, no rank each fail exactly the check they should. The same unit over the unfixed script fails `db_not_pinned` and `db_no_rank` on every entry. Every former `meta_value` call site (pin, rank, trash stamp twice) was read and moved.

**V8 names one more reader of the index's JSON**: besides the core (an old entry lacking `pinned`, `rank` or `created_at` is a miss and decoded again, `an_entry_without_a_required_field_is_decoded_and_written_again`), `mobile/tool/golden_path_check.py` reads that JSON from the device's database and follows its keys; it reads the typed fields.

Left alone: ADR-0033, P001, ADR-0027's revision entries and the dated design note (V13), `storage.md`'s trap (V8), and the heading "Title, registers, sets" in `document.md`, which `mobile/doc/architecture/editor.md` cites.

**For the maintainer to read at the accept** (drafted under RFC025 e): ADR-0039 (new rationale r23 typed `preference`, owner `user`, for the 2026-10-03 call; new section "The note's fields"; the revision entry), ADR-0015 `built_note`, ADR-0040's `copy_of` entry. ADR-0039 cites ADR-0024 in prose for the hold; no `depends_on` edge was added.

## Follow-up

- None filed. Noticed: `Session::note()` and `Account::note()` now answer an error for a broken note; no shell path can reach one, since every stored note is checked or written typed.
