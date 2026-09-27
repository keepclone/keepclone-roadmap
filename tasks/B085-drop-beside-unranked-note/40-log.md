# Log — B085

Branch `fix/B085-drop-beside-unranked-note`, cut from main at 818122d7
(F126's trash sweep already on it). Cargo target shared and warm, every
source touched before each build.

## Baseline (818122d7, before the first edit)

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1417 passed, 0 failed, 53 ignored
grep "and for a neighbour nobody has placed yet" notes.rs: one hit
  (rank_of's doc, :1065), as the plan expects before the change
grep "A MoveNote beside a note nobody has placed" application-api.md:
  no hit
```

## Red at the base

The eight tests (names carry `nobody_placed`) against 818122d7's code:
7 failed, and the 8th — a drop between two ranked notes ranks none of
the unranked — passed, which is today's behaviour; its red is its
mutation (M6 below). `ranking_the_notes_nobody_placed_moves_no_other_
note_in_any_view` was red at the base on its placement line, not on the
order line; the order line's red is M3.

## Mutations (each applied alone, the filter run, then restored)

```yaml
M1 rank_of reads an unplaced note as the end (today's reading):
  7 red — every claim but "ranks none on a ranked drop"
M2 Neighbour::ranked_above answers true for Unplaced (previous's rank
   handed on with no upper bound, today's far end):
  1 red — the ranked-previous / unplaced-next test
M3 the run sorted in reverse id order:
  6 red, the every-view test on its order assertion (:1673)
M4 archived notes left out of the run (the view's run):
  1 red — the hidden-note test
M5 the moved note left in the run:
  1 red — the unranked-moved-note test
M6 the run ranked on every move, in the ordinary arm:
  1 red — the ranked-drop test
```

The random-id tests ran 20 times after the fix: 20 x 9 passed.

## Notes

- `rustfmt` wanted a test signature at 80 columns and five statements
  re-wrapped; applied by hand, since the toolbox ships only
  `cargo fmt --check`.
- F126's seam: `sweep_trash` and `trash_window_start` sit above
  `Placing` in the same file and share nothing with it; the move's new
  scan ranks trashed unranked notes, which touches no trash stamp. A
  trashed note gets no conflict copy if another device purged it
  (ADR-0013: a note in this device's trash gets none), so ranking one
  cannot resurrect it.
- The pre-commit hook printed ten `cairn arch check` notices
  ("may_depend_on ... no import goes through any of its via") on
  slices this change does not touch; they predate the branch.

## Done gate

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1425 passed, 0 failed, 53 ignored (+8)
nobody_placed filter: 9 passed
porcelain over bindings, mobile, keepclone-document, application/: empty
grep rank_of's old sentence: nothing; grep the API paragraph: one line
```

Branch tip: 7ba1c850 (on 77a40c39, on 818122d7).
