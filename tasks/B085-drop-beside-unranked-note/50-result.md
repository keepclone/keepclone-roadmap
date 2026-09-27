# Result — B085

## Commit

Two commits on `fix/B085-drop-beside-unranked-note`, base 818122d7:

```text
fix(notes): land a drop beside a note nobody placed where it was aimed

rank_of answered None both for no neighbour and for a neighbour with
no rank, and rank_between reads None as no bound, while the manual
order stands unranked notes first: a drop beside one landed among the
ranked notes or at the far end.

A neighbour is now read three ways. Beside a note nobody placed, the
move ranks every such note in the account, in id order, below the
lowest rank, with the moved note placed among them, as the checklist
ranks a line without one (D16). A ranked previous before an unplaced
next goes to B077's move_after. All in the move's one transaction.
```

```text
doc(core): say what a drop beside a note nobody placed does

The API page described MoveNote's neighbours as ranked or absent; a
note carrying no rank is a third case with its own answer.

Closes B085
```

The first carries the code, the tests and the two doc comments in
`notes.rs`; the second the API page alone.

## Summary

`Placing::rank_of` now answers a `Neighbour`: `End`, `Unplaced` or
`Ranked(rank)`. `move_between` dispatches on it:

```yaml
previous Ranked, next Unplaced or not above it: move_after (B077)
previous Unplaced, or previous End and next Unplaced:
  place_among_unplaced
otherwise: write_rank_between, reading and writing exactly as before
```

`place_among_unplaced` scans the account once inside the move's
`checked_write` (`unplaced_run`): every note but the moved one that
carries no rank, sorted by id, and the lowest rank the other notes
carry. The moved note is inserted directly after `previous` (when it
is in the run), else directly before `next`, and `spread(None,
lowest, n)` ranks the whole run, each through `write_rank` (an open
note through its session, as B077's twins). V1-V7 taken as written.

Where to look hardest:

- The dispatch in `move_between`: the guard `!upper.ranked_above(lower)`
  now also sends a ranked previous before an unplaced next to
  `move_after`; End still answers `true`, so a ranked previous with no
  next is today's `rank_between(previous, None)`.
- The mutations behind the eight claims, in `40-log.md` (M1-M6); each
  was seen red and restored.
- The seam with F126 in the same file: none in code. The run includes
  trashed notes (V2), and a rank written to one touches no trash stamp;
  ADR-0013 r5 gives a note in this device's trash no copy when a
  tombstone arrives. An archived unranked note another device deleted
  for good does get a copy if this rank reaches it unsynced — the same
  as any write to a note there, B077's twins included.

## Changes

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  Neighbour (End / Unplaced / Ranked) with rank() and ranked_above();
  Placing::rank_of answers it; move_between's dispatch;
  place_among_unplaced and unplaced_run, new; Account::move_note's doc
  says what a neighbour nobody placed answers
core/crates/keepclone-core/tests/application.rs:
  eight MoveNote tests beside B077's (names carry nobody_placed), and
  helpers unplaced_notes, carries_a_rank, set_archived, without
core/doc/architecture/application-api.md:
  "A MoveNote beside a note nobody has placed ranks it with the moved
  one", after the not-ascending paragraph
```

## Tests

```yaml
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast: 1425 passed, 0 failed, 53 ignored
  (baseline 1417 passed, 53 ignored)
cargo test -p keepclone-core --test application nobody_placed:
  9 passed (1 existing + 8 new); 20 runs, 20 green
red at the base: 7 of 8; the 8th (a ranked drop ranks none) is
  today's behaviour, red under its mutation
git status --porcelain -- core/bindings mobile
  core/crates/keepclone-document core/crates/keepclone-core/src/application:
  nothing
grep "and for a neighbour nobody has placed yet" notes.rs: nothing
grep "A MoveNote beside a note nobody has placed" application-api.md:
  one line
```

B077's and B078's MoveNote tests are unedited and green. No device
step, as the plan says.

## Documentation

`Account::move_note`'s doc, `Placing::rank_of`'s doc and the API
page's paragraph. `messages.rs` (`Command::MoveNote`) untouched (V6);
no trap block (V7); no ADR.

## Follow-up (Findings)

- A foreign lowest rank: `spread(None, lowest, ..)` refuses one ending
  in `a` (the move answers Internal, nothing written) and reads `""` as
  no bound, ranking the run above a note the view sorts first. Not
  minted by this build; B188 ("Read a rank this build did not mint one
  way") is where it belongs, not a new task.
- F026's invariant, "every note carries a rank": the core admits an
  unranked note and ranks it only when a drop lands beside it. Whether
  it should be ranked on pull is a separate question (the plan's
  rejected alternative).
- A move naming neither neighbour (`None`, `None`) still mints `"n"`
  whatever the account holds, which places the note mid-account in any
  view that shows it with others. Not B085's case (no unranked
  neighbour); untested whether a shell ever sends it.
