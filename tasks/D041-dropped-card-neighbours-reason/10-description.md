# Correct the notes list's reasons for how a dropped card picks its neighbours

# Abstract

The notes list's documentation and comments in its drag code justify
their rules by saying the core does not check that the two neighbours of
a moved note are in order. Since B077 it does, placing the note right
after the first neighbour, so the stated reason is wrong and a developer
may keep or change the drag's rules for a reason that no longer holds.
One piece of that drag code, `_inOrder`, now repeats the core's rule in
the shell, and goes.

# Context

Found in `B085`'s preparation, 2026-09-27. Re-read at main d7065f1f.

```yaml
wrong reason, four places:
  mobile/doc/architecture/notes-list.md:623-628
    trap "A drop's neighbours come from the card's own section":
    "MoveNote ... does not check that they are in order"
  mobile/doc/architecture/notes-list.md:639-640
    "If the two kept are out of order ... the next becomes the card
    after the previous there" (describes _inOrder)
  mobile/doc/slices/list/list.md:72-75
    "The core ranks between the two it is given without checking their
    order"
  mobile/lib/notes/list/drag/card_drag.dart
    _inOrder (:178-193) doc: "the core does not check the order it is
      given"
    moveIn (:195-202) doc: "The core does not check that the two it is
      given are in order"
    CardMove (:5-9) doc: "places the note between them" - true only
      while the two ascend
what the core does (B077):
  core/doc/architecture/application-api.md:166-187
    "A MoveNote whose neighbours do not ascend lands after the previous"
  core/crates/keepclone-core/src/account/notes.rs:1119-1139
    move_between: previous ranked and next not ranked above it ->
    move_after: right after previous in the account's whole manual
    order, before whatever follows it there; twins re-ranked (D16).
    Both unplaced cases go to place_among_unplaced, which also puts
    the note after previous first
  core test: a_drop_between_neighbours_out_of_order_lands_after_the_previous
```

What still holds, and what does not:

```yaml
still true: a drag names neighbours from its own section. Pinned and
  Others are two runs of one rank order, interleaved. A card from
  across the boundary bounds nothing in this section: as previous of a
  card dropped at the head of Others, the core puts the card after
  every other card ranked below it - between the two if they ascend,
  right after it if not - which can be anywhere in Others
no longer true: that the core writes a rank outside the pair
```

Decided: **`_inOrder` goes; this is docs, comments and one code change
in `mobile/lib/`** (default, open to veto). `_inOrder` re-picks the next
neighbour from the section when the two are out of order there, so the
core gets an ascending pair. The core now does the same thing with the
pair as seen: it lands the note right after the previous. In the
section the person sees, both put the card right after the previous
card, before the card that follows it, and the order held until the
answer (`CardMove.appliedTo`) reads the previous first either way. So
`_inOrder` is a second copy of a core rule in the shell, which P001 r3
rules out ("what a shell never holds is a rule"), and it is the one
place the list sorts by what it holds (list.md: "the list never scans,
filters or sorts what it holds"). The only difference is invisible in
the view: where the card stands against notes it hides (archived,
trashed, the other section). The core's rule puts it right after the
previous in the whole account, which is B077's settled answer.

# Goal

The notes list's drop trap, its slice page and the drag's comments give
the reason the shell's rule exists as it is today, and the shell holds
no copy of the core's rule for neighbours that are out of order.

# Acceptance Criteria

- No page or comment under `mobile/` says `MoveNote` does not check its
  neighbours' order. The trap in `notes-list.md`, the rule in
  `doc/slices/list/list.md` and the doc comments on `CardMove` and
  `CardDrag.moveIn` say what the core does with the pair (between them
  when they ascend, right after the previous when not, naming
  `core/doc/architecture/application-api.md`) and why the drag still
  names only its own section's cards.
- `_inOrder` is gone: a drop whose two neighbours a redraw put out of
  order mid-drag sends them as the person saw them.
- What the person sees is unchanged: such a card is held at the gap,
  and drawn after the answer, right after the previous card the person
  saw.

# Evidence

- `B085`'s preparation, 2026-09-27
- the lines in Context, at d7065f1f
- `B077` (archived) — the core's out-of-order rule
- `P001` r3 — a shell holds no rule
