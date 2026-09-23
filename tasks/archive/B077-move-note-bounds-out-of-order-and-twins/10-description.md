# Land a drop whose neighbours are out of order after the previous, and mint distinct ranks between equal twins

# Abstract

`rank_between` never compares its bounds, so `MoveNote` between
neighbours whose ranks are out of order writes a rank that is not
between them. A drop between two notes that carry the same rank lands
after both. Neither case is refused, and neither lands where the person
aimed.

# Context

```yaml
keepclone-document/src/rank.rs:59-106: checks alphabet and last letter
  only. ("u","g") -> "n"; ("n","n") -> "nn", after both. :42-43 says
  "the caller breaks the tie"; no caller does.
keepclone-core/src/account/notes.rs:516-550 move_note, rank_of: no
  comparison
keepclone-core/src/application/views.rs:196-214: Manual = rank, then id
keepclone-document/src/editor/ranks.rs:1-10,94-137: the checklist
  re-ranks tied lines between the ranks around the tie (D16); notes do
  not
frontend/lib/notes/presentation/notes_list/layout/note_reorder_drag.dart
  :110-125: the old client held the ranks and let twins "land beside
  the pair rather than between"; it never met an out-of-order pair,
  since it sent the ranks of the list it had sorted itself
```

Twins arise when two devices drop notes between the same pair: each
device mints the same rank. An out-of-order pair comes from a view the
shell holds while a pass reorders it: F119 pauses the view from lift
to answer, so a pass pulled mid-drag can move a neighbour under the
finger. F119 cannot rule either out in Dart, because the shell holds
no ranks.

**Both are answered by landing the note, not by refusing it** (settled
at preparation, open to veto). A refusal costs the person the drop: the
card slides back with a sentence and they drag again, for a state they
cannot see. Keep says nothing on a reorder either. So:

- **Out of order:** the note lands directly after `previous` in the
  account's manual order. The person dropped it under that card, and
  after the redraw it is still under it.
- **Twins:** every note holding the tied rank is re-ranked, in its
  order, together with the moved note, between the nearest ranks below
  and above the tie across the whole account, as the checklist does.

No `Failure` variant and no message change: the bindings do not
regenerate and `mobile/` is untouched. `rank_between` itself refuses
bounds that are not strictly ascending, so no caller can mint a rank
outside its bounds again.

# Goal

A `MoveNote` lands the note strictly between the two notes it names;
where they are no longer in that order, directly after `previous`.

# Acceptance Criteria

- `rank_between` refuses bounds that are equal or out of order with a
  `RankError` naming both, and its doc and `tests/rank.rs` say so.
- Bounds out of order: `MoveNote` answers `Done` and the note stands
  directly after `previous` in the manual view; no other note moves.
- Equal bounds: `MoveNote` answers `Done`, the note stands between the
  twins, and no re-ranked note changes place against any note outside
  the tie, in any view.
- A two-device test beside `tests/application.rs`'s
  `a_note_moved_between_two_neighbours_lands_between_them`: two drops
  between the same pair converge to twins, and a third drop between
  those twins lands between them on both devices.
- `Command::MoveNote`'s doc and the API page's MoveNote paragraph say
  what an out-of-order pair and a tie answer.
- The core gate (fmt, clippy -D warnings, test) is clean; nothing under
  `core/bindings` or `mobile/` changes.

# Evidence

- `rank.rs:39-106`, `account/notes.rs:516-550`, `editor/ranks.rs:94-137`
- F119's plan: "out-of-order ranks give a wrong rank"
- F060's open question "Do the ties survive?" (v5, after the twins)
