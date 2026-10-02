# Correct the notes list's reasons for how a dropped card picks its neighbours

# Abstract

The notes list's documentation and two comments in its drag code justify
their rules by saying the core does not check that the two neighbours of
a moved note are in order. Since B077 it does, placing the note right
after the first neighbour, so the stated reason is wrong and a developer
may keep or change the drag's rules for a reason that no longer holds.
Some of that drag code may now repeat a rule the core owns, which the
task settles.

# Context

Found in `B085`'s preparation, 2026-09-27.

```yaml
read at eb105d44:
  mobile/doc/architecture/notes-list.md:425-450
    "### A drop's neighbours come from the card's own section"
    trap binds masonry_section.dart, drag/card_drag.dart,
    layout/masonry_layout.dart
    "MoveNote writes the rank between the ranks of the two notes it is
    given, and does not check that they are in order" - then: the last
    pinned card named as previous of a card dropped at the head of
    Others "gives a rank that is not between the two"
  mobile/lib/notes/list/drag/card_drag.dart
    moveIn (:195-205) doc: "The core does not check that the two it is
      given are in order, so a neighbour from across the pinned
      boundary would place the note somewhere that is not between them"
    _inOrder (:178-192): re-picks next from the view as it is now when
      previous and next no longer stand in that order - "the core does
      not check the order it is given"
  core/doc/architecture/application-api.md:144-156 (B077)
    "A MoveNote whose neighbours do not ascend lands after the
    previous": the note lands directly after the previous in the
    account's manual order; twins are re-ranked (D16); no refusal
```

What still holds, and what does not:

```yaml
still true: a drag names neighbours from its own section - a card from
  across the pinned boundary is a neighbour the person did not drop
  beside, and B077's "after the previous" would honour the wrong one
no longer true: that the core writes a rank outside the pair; it lands
  the note after the previous, never somewhere nobody dropped it
in question: _inOrder - the core now lands an out-of-order pair after
  the previous, which is what _inOrder arranges by re-picking next;
  whether it is a second copy of B077's rule (P001: one core, only
  pixels and input twice) or still decides something the core cannot
  (the view the person saw) was not read through
```

## Open questions

- **Doc only, or code too.** The default: the trap and the two
  comments give the reason that holds (the section is what the person
  saw), and `_inOrder` stays if it decides something only the shell
  knows, with its comment saying what. If it only repeats B077, it
  goes, and its tests with it — then this is a T task in `mobile/`.

# Goal

The notes list's drop trap and the drag's comments give the reason
the shell's rule exists as it is today, and the shell holds no copy
of a rule the core owns.

# Acceptance Criteria

- `notes-list.md`'s trap no longer says `MoveNote` does not check its
  neighbours' order; it states what the core does with a pair that
  does not ascend (naming `application-api.md`) and why the drag still
  names its own section's cards.
- `CardDrag.moveIn`'s and `_inOrder`'s comments say the same; or
  `_inOrder` is gone with the reason recorded in the result.
- `cd mobile && fvm flutter analyze` is clean, and `fvm flutter test`
  green if any code changed.

# Evidence

- `B085`'s preparation, 2026-09-27
- `mobile/doc/architecture/notes-list.md:425-450`,
  `mobile/lib/notes/list/drag/card_drag.dart:156-205`,
  `core/doc/architecture/application-api.md:144-156` at eb105d44
- `P001` — only pixels and input are written twice
