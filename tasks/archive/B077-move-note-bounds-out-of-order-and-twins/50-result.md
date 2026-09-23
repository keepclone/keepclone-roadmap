# Result — B077

## Commit

```text
fix(notes): land a dropped note under the card it was dropped on

MoveNote handed its neighbours' ranks to rank_between, which never
compared them. Neighbours a pass had reordered under the drag gave a
rank outside them, and twins two devices had minted gave one after
both: the note landed somewhere the person did not aim, silently.

The note now lands directly after the previous one in the account's
manual order. Where the note following it there holds the same rank,
the tie is re-ranked with the moved note, in its order, between the
ranks around it account-wide, as the checklist does. Nothing is
refused and no message changes. rank_between refuses bounds that do
not ascend, so no caller mints a rank outside its bounds again.

Closes B077
```

## Summary

`Account::move_note` resolves bounds that do not strictly ascend
instead of handing them on: it finds the note that follows `previous`
in the account's `(rank, id)` order (the moved note left out). A tied
successor means twins, and the tie is spread with the moved note after
`previous`; otherwise the note takes a rank between `previous` and that
successor, so where `previous` is the last twin by id only the moved
note is written. The moved note is read before anything is written,
so a gone note between twins is refused with the twins untouched. The
scan runs only on this path. `rank_between` gained
`RankError::NotAscending { previous, next }`; an empty bound stays no
bound. Look at `move_after`, `spread_tie` and `write_spread` in
`account/notes.rs`.

**Can a storage error mid-spread reorder the twins?** No. The spread
writes the twins before the moved note: those ranked below the tie
from the lowest up, those above it from the highest down. At any
failure point, every twin still holding the tie sorts after every twin
already written below it and before every one written above, and the
unwritten twins keep their id order among themselves. The new ranks all
lie between the ranks around the tie in the whole account, so no twin
passes a note outside it. What the person sees: the drop is refused
with `Internal`, the card slides back to where it was, and the twins
stand in the order they had. A retry either finds the tie still there
(re-spread, deterministic) or finds `previous` and `next` apart and
mints between them as usual. The moved note is written last, so the
move lands only if every twin landed.

## Changes

```yaml
core/crates/keepclone-document/src/rank.rs:
  RankError::NotAscending; rank_between refuses previous >= next (an
  empty bound is no bound); its doc says why and drops the claim that
  the caller breaks the tie
core/crates/keepclone-document/tests/rank.rs:
  the refusal names both bounds; an empty bound is never out of order
core/crates/keepclone-core/src/account/notes.rs:
  move_note's doc and bound resolution; private move_after,
  manual_order, spread_tie, write_spread, write_rank_between,
  write_rank; free spread (the checklist's halving, over notes) and
  unwritable_rank. rank_of, rank_above_every_note unchanged
core/crates/keepclone-core/src/application/messages.rs:
  Command::MoveNote's doc: an out-of-order pair and a tie answer Done
core/crates/keepclone-core/tests/application.rs:
  seven MoveNote tests after B078's four, the two-device one on
  TwoDevices, two of them refusals of a note deleted for good (between
  twins, and between ascending neighbours); twins() titles its notes
  against their ids; imports the fixture's sync
core/doc/architecture/application-api.md:
  "A MoveNote whose neighbours do not ascend lands after the previous"
```

## Tests

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test:                                 912 passed, 0 failed (903 + 9 new)
git status --porcelain -- core/bindings mobile:           empty
grep "the caller breaks the tie" .../src/rank.rs:          empty
```

Each load-bearing test was seen red before the fix and under its
mutation; 40-log.md has the table. Not checked on a device: the shell
does not change.

## Documentation

- Updated: `rank_between`'s doc, `Account::move_note`'s,
  `Command::MoveNote`'s, and the API page's paragraph.
- Left alone: ADR-0015. It says only that a rank is minted between two
  items and says nothing about ties or bound order, so the rule is not
  changed in substance. `core/doc/architecture/document.md` describes
  the checklist's ties and single-bound refusals, both unchanged.

## Known limits

- **The mid-spread answer above is argued, not tested.** Pinning it
  needs a storage fake that fails after a given number of writes, and
  none exists.
- **Two offline drops between the same twins can land one slot off.**
  If two devices each drop a note between the same twins, naming
  different twins as `previous`, each device spreads the tie its own way
  and the merged ranks can put one note a slot away from where it was
  dropped. Both devices show the same order. Not fixed. The API page
  says so in one sentence.

## Follow-up

- An unranked neighbour keeps its reading as no bound (B085's).
- The re-ranked twin open in an editor takes one undo step there, as
  any register written through a session does; no test drives that
  case.
