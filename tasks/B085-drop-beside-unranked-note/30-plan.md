# Plan — B085

## Analysis (at ff4cfbc8)

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  Account::move_note (:732-756): checked_write; the Missing probe for
    the three ids, then Placing::move_between; answers Done (B078)
  Placing::move_between (:812-830): rank_of x2; previous and next both
    ranked and not ascending -> move_after; everything else ->
    write_rank_between(lower, upper)
  Placing::rank_of (:966-980): None for no neighbour AND for a
    neighbour with no rank. This conflation is the defect
  Placing::move_after, manual_order, spread_tie (:835-907): B077; the
    account-wide (rank, id) order of ranked notes, the moved one left out
  Placing::write_rank (:939-964): through the open session, else the row
  spread (:1059-1074): count ascending ranks strictly between two bounds
core/crates/keepclone-core/src/application/views.rs:196-200:
  Axis::Rank(None) < Axis::Rank(Some(_)); the id closes every order, so
  the unranked notes stand first, in id order, in every manual view
core/crates/keepclone-document/src/editor/ranks.rs:94-117:
  span_to_rerank: unranked lines next to the gap are re-ranked with
  the placed line (D16), the precedent this plan follows
core/crates/keepclone-core/tests/application.rs:
  :955 a_note_nobody_placed_leads_the_manual_order makes an unranked
  note with set_note_meta(.., MetaKey::Rank, None); :1149-1500 the
  MoveNote tests (B078, B077), ranked_note(), twins(), moved_between()
mobile/lib/notes/list/drag/card_drag.dart:
  names the two cards either side of the gap by id; holds no rank.
  Unchanged
old client (frontend/lib/notes/.../note_reorder_drag.dart:110-125,
  notes_table.dart:42-55, note_snapshot.dart:187-199):
  every note carried a rank; a payload without one was refused, so a
  drop beside an unranked note could not happen
```

How an unranked note reaches an account: a record this build did not
write (the rank register absent or not text), or a note minted when the
account's lowest rank is one `rank_between` refuses. No command writes
the rank register but `MoveNote`, and the app offers no way to make
one. The case is a failure edge (D023), which is why the fix may cost a
one-time write per unranked note.

## Implementation Strategy

Core only, inside `Placing` (the move's one transaction):

1. **Read a neighbour three ways**: the end of the order (no id),
   a note nobody has placed (named, no rank), or a rank. `rank_of`
   stops folding the second into the first.
2. **Dispatch** in `move_between`:

   ```yaml
   previous ranked, next unplaced:
     not ascending (unranked sorts first) -> move_after(previous),
     B077's rule, unchanged
   previous unplaced, or no previous and next unplaced:
     place among the unplaced (3)
   otherwise:
     as today (ranked or end on both sides; B077 for not ascending)
   ```

3. **Place among the unplaced**: in the same transaction, read every
   note once; take every note but the moved one that carries no rank,
   in id order (the order every manual view shows them), across the
   whole account, archived and trashed included; take the lowest rank
   in the account, the moved note left out. Put the moved note directly
   after `previous` when `previous` is unplaced, else directly before
   `next`. Spread `count` ranks strictly below that lowest rank
   (`spread(None, lowest, count)`), and write each through `write_rank`
   (an open note through its session, as B077's twins).

Why it keeps every other note in place: the run is ranked in the order
the views already show it, and every new rank is below every rank in
the account, so each unranked note keeps its place against every other
note, hidden ones included, and the moved note is the only one that
moves.

A drop between two ranked neighbours (or a ranked one and an end) reads
and writes exactly what it does today: the account scan runs only on
B077's path and this one.

Rejected on the way:

```yaml
"below every rank" alone (rank_between(None, lowest)):
  lands after the whole run; cannot put a note between two unranked
  notes, which have nothing to place against. Fails the Goal
the tail of the run only (from the drop to the run's end):
  fewer writes, but leaves unranked notes in the account and departs
  from D16, which re-ranks the whole unranked span by the gap. V2
the run as the view shows it:
  an archived or trashed unranked note would keep leading and pass the
  ranked run once it is back; bounds are the account's, as B077's
a new Failure / refusal:
  a message change, and the person pays for a state they cannot see
rank every unranked note on pull or at the view:
  a write no command asked for; F026's invariant is a separate question
  (Findings)
```

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  Placing::rank_of (the three-way reading, its doc), move_between (the
  dispatch), new private helper(s) for the unplaced run (may share
  manual_order's one scan); Account::move_note's doc
core/crates/keepclone-core/tests/application.rs:
  the MoveNote tests below, beside B077's; names contain nobody_placed
core/doc/architecture/application-api.md:
  a paragraph after "A MoveNote whose neighbours do not ascend lands
  after the previous" (:144), opening "A MoveNote beside a note nobody
  has placed"
```

## Task Checklist

- [ ] P0 Baseline: the core gate green before the first edit; record
      the counts in `40-log.md`.
- [ ] P1 The load-bearing tests below, each seen red against today's
      code.
- [ ] P2 `rank_of`'s three-way reading and `move_between`'s dispatch;
      previous ranked + next unplaced goes to `move_after`.
- [ ] P3 Placing among the unplaced; P1 green; each mutation below seen
      red, then restored.
- [ ] P4 Docs: `rank_of`, `Account::move_note`, the API page paragraph.
      The gate.

## Load-bearing tests (each seen red first; the mutation a reviewer repeats)

Each asserts on `fresh_ids(.., ViewSort::Manual, ..)`, except the last,
which is about what is written.

| Claim | Mutation |
|---|---|
| between two unranked notes, the moved note stands between them; answer `Done` | read an unplaced neighbour as no bound (today's) |
| no `previous`, `next` the first unranked note: the moved note stands first | the same |
| `previous` the last unranked note, no `next` (a section holding only unranked notes): it stands last in its section, and before every ranked note in a view that shows them together (the red is not visible in the section alone) | the same |
| `previous` ranked, `next` unranked: it stands directly after `previous` | hand `previous`'s rank on with no upper bound (today's) |
| every note but the moved one keeps its order against every other, in Notes and in Archive | rank the run in an order other than the id |
| an archived unranked note whose id falls between two unranked neighbours keeps its place between them once unarchived | take the run from the view, not the account |
| a moved note that is itself unranked, dropped inside the run, lands where dropped | leave the moved note in the run |
| a drop between two ranked neighbours ranks none of the account's unranked notes | rank the run on every move |

## Boundaries

- **Core only, inside `Placing`** in `account/notes.rs`: `rank_of`,
  `move_between`, new private helpers, `spread`/`write_rank` reused.
  `Account::move_note`'s transaction and Missing probe are B078's and
  keep their shape; only its doc changes.
- **`rank.rs` does not change**: `None` stays no bound for
  `rank_between`, which the checklist and `rank_above_every_note` rely
  on.
- **`views.rs` does not change**: an unranked note keeps leading the
  manual order (`a_note_nobody_placed_leads_the_manual_order` unedited).
- **`create_note`, `rank_above_every_note` and `fork.rs` keep what they
  mint**, including leaving a note unranked on a foreign lowest rank.
- **`messages.rs` does not change, doc comments included**:
  flutter_rust_bridge copies them into the committed Dart
  (`mobile/packages/keepclone_core/.../application/messages.dart:391`),
  so a sentence there is a regeneration. Nothing under `core/bindings`
  or `mobile/` changes.
- **`editor/ranks.rs` and the checklist do not change.**
- **B077's and B078's tests are not edited.**
- **A rank `rank_between` refuses (foreign, `""`, ending in `a`) is not
  handled here**; a move beside one keeps answering as today (Findings).
- No ADR changes. ADR-0015 says a rank is minted between two items;
  ranking the unplaced run with the moved note is the checklist's way
  and B077's for twins, not a new rule on the record.

## Open to veto

| # | Question | Default | Alternative |
|---|---|---|---|
| V1 | The answer | rank the unplaced run with the moved note (D16) | read unranked as below every rank: lands after the run, fails the Goal |
| V2 | How much is ranked | every unranked note in the account, archived and trashed included, once | only the run from the drop to its end: fewer writes, unranked notes stay |
| V3 | No `previous`, `next` unranked | directly before `next` | first of the whole run (same in the view; differs only for a hidden note) |
| V4 | `previous` ranked, `next` unranked | B077's `move_after(previous)` | ranked previous with no upper bound: today's far end |
| V5 | An unranked note open in an editor | written through its session, one undo step there, like B077's twins | outside undo, a `Session` method in `keepclone-document` |
| V6 | `Command::MoveNote`'s doc | untouched: it says nothing false, and a change is a doc-only regeneration | a sentence, and the regeneration as the one bindings change in flight |
| V7 | Where the rule is written down | a paragraph on the API page and the two doc comments; no `trap:` block | a trap on the API page binding `account/notes.rs` |

## Definition of done

The lead names the cargo target directory (a warm one; B077 ran on
another worktree's via `CARGO_TARGET_DIR`); touch the changed sources
before a shared-target run.

```sh
cd core && cargo fmt --check                          # clean
cd core && cargo clippy --all-targets -- -D warnings  # clean
cd core && cargo test                                 # all green
cd core && cargo test -p keepclone-core --test application nobody_placed
      # 9 or more passed: the 1 existing + the 8 above
git status --porcelain -- core/bindings mobile core/crates/keepclone-document core/crates/keepclone-core/src/application
      # prints nothing
grep -n "and for a neighbour nobody has placed yet" core/crates/keepclone-core/src/account/notes.rs
      # prints nothing
grep -n "A MoveNote beside a note nobody has placed" core/doc/architecture/application-api.md
      # one line
```

No device step: the shell does not change and nothing in the app makes
an unranked note, so an emulator cannot reach the case; an ordinary
drop is covered by the existing MoveNote tests.

## Risks

- **A large unranked run** makes one drag write every such note, each a
  snapshot upload (ADR-0015 r1). Shows as a long push after one drop;
  accepted because the run is foreign data and is ranked once.
- **A foreign lowest rank**: `spread(None, lowest, ..)` refuses one
  ending in `a` (answered `Internal`, nothing written, as a move beside
  such a rank today), and reads `""` as no bound, so the run would be
  ranked above a note the view sorts first. Neither is minted by this
  build; do not widen scope, name it in the result.
- **`manual_order` shared with B077's path**: if the scan is widened to
  return the unplaced ids too, B077's mutation table must still go red
  (its tests are the check).
