# Result — B078

## Commit

```text
fix(notes): name the note that is missing when a move is refused

A move whose neighbour was gone answered NoSuchNote with the moved
note's id, so a shell read "a neighbour moved away" as "your note is
gone". The refusal carries the missing note's id instead, the moved
note first, then previous, then next, found by reading them after the
refusal. No variant changes and nothing regenerates.

Closes B078
```

## Summary

`Application::move_note` keeps `Account::move_note` as it is (B077's)
and, on a `NoSuchNote`/`RecordDeleted` refusal only, reads the moved
note, `previous` and `next` in that order and names the first whose
read answers `NoSuchNote`/`RecordDeleted`; the moved note when none
does. A read failing for another reason names nothing (not pinned: no
fake makes a read fail that way; 40-log.md). The id goes through the
unchanged `done`/`refused`, so every other command maps as before and
`refused()` in `application/notes.rs` and `application/editor.rs` are
not made to differ. The probe needs no shared transaction on
`delete_forever`'s argument (one command at a time, a pull only in
`SyncPass`). `Failure` is unchanged in shape; the shell is unchanged.

## Changes

```yaml
core/crates/keepclone-core/src/application/notes.rs:
  move_note chooses the id on a not-there refusal; first_missing is
  the probe; both documented
core/crates/keepclone-core/src/application/messages.rs:
  doc comments only - Command::MoveNote says which id a refusal names;
  Failure::NoSuchNote says whose id it carries, a neighbour's on a move
core/crates/keepclone-core/tests/application.rs:
  four tests (below) and three small helpers
core/doc/architecture/application-api.md:
  "A refused MoveNote names the note that is missing", under MoveNote
```

## Tests

```yaml
new, each asserting the reply and an unchanged manual order:
  - a_move_after_a_neighbour_deleted_for_good_names_that_neighbour
  - a_move_before_a_neighbour_this_device_does_not_hold_names_that_neighbour
  - a_move_of_a_note_deleted_for_good_names_the_moved_note
  - a_move_with_the_note_and_a_neighbour_both_gone_names_the_moved_note
mutations: 40-log.md, one per test, each seen red
gate: cargo fmt --check, cargo clippy --all-targets -- -D warnings,
  cargo test - all clean; core/bindings and mobile untouched; no
  NoSuchNeighbour anywhere in core or mobile/lib
```

## Documentation

The API page and both doc comments say which id a refused move names.
`Account::move_note`'s own doc is B077's and was left alone.

## Follow-up

None.
