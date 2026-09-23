# Log — B077

## Baseline (628429a, before the first edit)

```yaml
cargo fmt --check:                          clean (exit 0)
cargo clippy --all-targets -- -D warnings:  clean (exit 0)
cargo test:                                 903 passed, 0 failed, 74 binaries
```

Branch cut from 628429a (main at execution), not e1a18cb: T066 and
B078 landed since the plan. B078's `Application::move_note`,
`first_missing` and `is_missing` are untouched.

## Deviations from the plan

- **Target directory.** The gate lines name agent2's target; the lead
  directed the main checkout's (`keepclone/core/target`), since agent2's
  is in use by another review. Sources touched before every run.
- **Out of order and tie are one rule.** `move_after` finds the note
  that follows `previous` in the account's `(rank, id)` order, the
  moved note left out. When that one holds `previous`'s rank, the tie
  is spread; otherwise the note takes a rank between `previous` and it.
  A tie whose `previous` is the last twin by id (a stale view named
  them in the other order) therefore writes only the moved note, which
  lands after `previous` exactly as the full spread would place it.
- **The moved note is checked first on this path.** `move_after` reads
  the moved note before any write, so a move of a gone note between
  twins writes no twin and B078's probe names the moved note, keeping
  "nothing is written".
- **The self-twin test moves the highest id**, not any. With the
  lowest, the mutation "leave the moved note in the tie" stays green:
  the note's second entry is written last with the right rank. With the
  highest, its own entry lands after both twins and the test goes red.
- **Write order of a spread tie** (the plan's risk): the twins spread
  below the tie are written from the lowest up, those above it from the
  highest down, the moved note last; a twin already at its new rank is
  not rewritten. Chosen so a storage error midway cannot reorder the
  twins; within `write_spread`, no scope added.

## Surprise

B078's `a_move_of_a_note_deleted_for_good_names_the_moved_note` moves
between neighbours out of order: each note created ranks before every
note, so `previous` (created first) sorts after `next`. It passed before
because the bogus rank was minted and then the write failed on the
missing note. Under mutation 1 below it goes red with it.

## Red first

Before the fix (P1): `bounds_equal_or_out_of_order_are_refused_naming_both`
answered `Ok("nn")`; the four single-device MoveNote tests and the
two-device one failed (Refused/Internal once `rank_between` refused, and
the hidden-note test by the twins landing after both). The two-device
test's own precondition (the two drops are twins on both devices) held.

Mutations on the finished code, each restored after:

| Test | Mutation | Seen |
|---|---|---|
| `bounds_equal_or_out_of_order_are_refused_naming_both` (tests/rank.rs) | `NotAscending` defined, `require_ascending` not called | `left: Ok("nn")` |
| `a_drop_between_neighbours_out_of_order_lands_after_the_previous` | `move_note`'s guard `lower >= upper` -> `lower == upper` (next handed through) | Refused/Internal NotAscending "n" "g" |
| `a_drop_between_twins_lands_between_them` | `move_after`'s tie arm `if tied == rank` never matches (spread skipped) | Refused/Internal NotAscending "n" "n" |
| `re_ranked_twins_keep_their_place_against_a_note_the_view_hides` | `manual_order` also skips archived notes (the view's bounds) | second twin after the unarchived note |
| `a_drop_between_twins_two_devices_made_lands_between_them_on_both` | spread skipped, as above | Refused/Internal on the third drop |
| `a_note_that_is_itself_a_twin_of_both_neighbours_lands_between_them` | `manual_order`'s `if id == moved_id` -> `if id == moved_id && false` | moved note after both twins |

The spread-skipped mutation also turns the self-twin and hidden-note
tests red.
