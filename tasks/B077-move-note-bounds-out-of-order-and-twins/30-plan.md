# Plan — B077

## Analysis (at e1a18cb)

```yaml
document/src/rank.rs:59-106   rank_between: alphabet and last letter
  checked, order never; ("u","g") -> "n", ("n","n") -> "nn"
core/src/account/notes.rs:523-535  move_note: rank_of x2, rank_between,
  set_note_meta through apply_to_note
core/src/account/notes.rs:583-596  rank_above_every_note: the one
  account-wide rank scan
core/src/application/views.rs:176-199  Manual: rank (none first), id
document/src/editor/ranks.rs:94-137  span_to_rerank + spread: the tie
  and the placed lines spread between the ranks around it (D16)
old client: sorted ranks itself, never out of order; twins landed
  "beside the pair" (note_reorder_drag.dart:110-125)
```

## Implementation Strategy

Resolve the bounds in `Account::move_note`, never refuse:

1. Read `previous` and `next` ranks as today (`rank_of`).
2. **Out of order** (`previous > next`, both ranked): `next` becomes
   `previous`'s successor in the account's manual order (the lowest
   rank above it, the moved note left out), so the note lands directly
   after `previous` in every view.
3. **Tie** (the bounds now equal): collect every note holding that rank
   (the moved note left out) in id order, put the moved note after
   `previous`, and spread them all between the highest rank below the
   tie and the lowest above it, account-wide. Write each changed rank.
4. Otherwise `rank_between` as today.

The scan reads every note, like `rank_above_every_note`, only when the
bounds are not strictly ascending. The spread is deterministic, so two
devices resolving one tie mint the same ranks. `rank_between` refuses
`previous >= next`: `RankError::NotAscending { previous, next }`.

Rejected: a new `Failure` (a message change, and a second drag the
person pays for); "before next" (a drop reads as "under this card");
bounds from the view (reorders against archived notes once back);
`editor::ranks::spread` (`pub(super)`; a notes-side one is a few lines).

## Files to Modify

```yaml
core/crates/keepclone-document/src/rank.rs: NotAscending; doc :39-58
core/crates/keepclone-document/tests/rank.rs: the refusal
core/crates/keepclone-core/src/account/notes.rs: move_note's bound
  resolution, the tie spread, the scan; the doc on move_note
core/crates/keepclone-core/src/application/messages.rs: MoveNote doc
core/crates/keepclone-core/tests/application.rs: the tests below
core/doc/architecture/application-api.md: MoveNote paragraph (:134)
```

## Task Checklist

- [ ] P0 Baseline gate green; P1 the tests below, each seen red.
- [ ] P2 `rank_between` refuses unordered bounds; its doc drops "the
      caller breaks the tie". Every caller still hands strict bounds
      (`editor/ranks.rs`, `editor.rs:340`, `fork.rs:217`, notes.rs).
- [ ] P3 `Account::move_note`: out of order, then tie, then as today.
- [ ] P4 Docs (`move_note`, `Command::MoveNote`, API page); the gate.

## Load-bearing tests (each seen red first; the mutation a reviewer repeats)

| Claim | Mutation |
|---|---|
| `rank_between` refuses equal and out-of-order bounds, naming both (`tests/rank.rs`) | remove the comparison |
| out of order: `Done`, the note stands directly after `previous` in the manual view, every other note keeps its order | hand `next` through unchanged |
| twins: `Done`, the note stands between the twins, the twins keep their order | skip the tie spread |
| a re-ranked twin keeps its place against a note outside the tie that the view does not show (archived, ranked just above the tie), once it is back in the view | take the spread's bounds from the view's cards |
| two devices: two drops between one pair, synced, are twins; a third drop between them lands between on both devices (beside the existing move test) | skip the tie spread |
| a moved note that is itself a twin of both bounds lands between them | leave the moved note in the tie |

Each asserts on `fresh_ids(.., ViewSort::Manual, ..)`, not on ranks.

## Boundaries

- Core only, and within B077's seam: `rank.rs`, `Account::move_note`,
  `rank_of`, new private helpers in `account/notes.rs`.
  `Application::move_note`, `refused()`/`done()` are B078's.
- No `Failure` variant, field or rename; `messages.rs` changes in doc
  comments alone; nothing under `core/bindings` or `mobile/` changes.
- `editor/ranks.rs` and the checklist do not change; tests unedited.
- `rank_above_every_note` and `fork.rs` keep what they mint; an
  unranked neighbour keeps today's reading (no bound).

## Open to veto

| Question | Default | Alternative |
|---|---|---|
| Out of order | lands after `previous`, `Done` | new `Failure` (e.g. `NeighboursOutOfOrder`): refusal, card slides back; message change, runs alone after B076 |
| Twins | re-ranked with the moved note, account-wide | refused with that same new variant |
| `rank_between` | refuses `previous >= next` | stays unchecked; only `move_note` guards |
| Re-ranked twin open in an editor | written through its session like any register (`apply_to_note`); one undo step there | outside undo, B080's way: a `Session` method in `keepclone-document` |

## Definition of done

```sh
cd core && touch crates/keepclone-document/src/rank.rs \
  crates/keepclone-core/src/account/notes.rs && cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target \
  cargo clippy --all-targets -- -D warnings       # clean
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target \
  cargo test                                      # all green
git status --porcelain -- core/bindings mobile    # prints nothing
grep -n "the caller breaks the tie" core/crates/keepclone-document/src/rank.rs
                                                  # prints nothing
```

## Risks

- A caller handing equal bounds starts refusing (P2); the checklist's
  tests show it (none expected: `span_to_rerank` widens a tie).
- The tie spread writes several notes; a storage error midway (an
  `Internal`) can leave one twin re-ranked and one not. Say in the
  result whether that can reorder; do not widen scope.
- B078 wraps `Account::move_note`'s refusals; the second rebases.
