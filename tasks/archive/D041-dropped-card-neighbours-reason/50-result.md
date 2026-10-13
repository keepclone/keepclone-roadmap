# Result — D041

## Commit

Committed as ee640e40 on branch
`refactor/D041-dropped-card-neighbours-reason`, cut from main a3fd0a86,
with the maintainer's permission passed on by the lead:

```text
refactor(notes): let the core place a card dropped between swapped neighbours

The notes list's trap, its slice page and the drag's comments said
MoveNote does not check that its two neighbours are in order. Since
B077 it does: it lands the note right after the previous. The shell
still re-picked the next neighbour when a redraw had swapped the pair
(_inOrder), a second copy of the core's rule. It goes; the drop sends
the pair as the person saw it, and the docs give the reason the
section rule holds today.

Closes D041
```

## Summary

- `CardDrag.moveAcross` sends the two kept neighbours as the person saw
  them. `_inOrder`, which re-picked the next from the redrawn section
  when the two were out of order there, is removed.
- What the person sees does not change: the held order
  (`CardMove.appliedTo`) and the core's out-of-order rule both put the
  card right after the previous.
- The trap "A drop's neighbours come from the card's own section"
  (`mobile/doc/architecture/notes-list.md`), the rule in
  `mobile/doc/slices/list/list.md` and the docs of `CardMove`,
  `CardDrag.moveIn` and `CardDrag.moveAcross` now say what the core does
  with the pair and why a drag still names only its own section's cards.

Steps the lead took over (task-execute, "Under a lead"): `roady task
start`, `roady task review` and the store commit; the code commit was
made here, on the task branch.

## Acceptance Criteria

1. **No page or comment under `mobile/` says `MoveNote` does not check
   its neighbours' order; the five places say what the core does and why
   the drag names only its own section.**
   - `rg -U -n "_inOrder|not\s+check|without\s+checking" mobile` (multi-line,
     so a wrapped phrase is caught): at a3fd0a86 it finds
     `card_drag.dart:180`, `:199`, `list.md:73`, `notes-list.md:624`
     and `_inOrder` itself; on the branch it finds only unrelated lines
     ("Its top is not checked" in four screen tests, "A replayed walk is
     not checked" in `fake_core_client.dart` and `slices/core/core.md`).
   - Reading: the trap (`notes-list.md`, "`MoveNote` places the note
     against the two notes it is given ...") says between when they
     ascend, right after the previous when not, names
     `core/doc/architecture/application-api.md` and its heading, and says
     the last pinned card bounds nothing in Others: named as previous, it
     puts the card after every other card ranked below it, which can be
     anywhere in Others, and the head only when no card there is ranked
     below it. `list.md` says the same rule, names the same page, and
     says Pinned and Others interleave, so a neighbour from across the
     boundary can land the card where nobody dropped it. `CardMove`'s doc
     says between or right after the previous, naming ADR-0015 and the
     same page. `moveIn`'s doc says the rule, names the same page, and
     says why a neighbour from across the pinned boundary is never named.
     `moveAcross`'s doc says two kept that are out of order are named as
     they are. `CoreNotes.moveNote`'s doc (`mobile/lib/core/core_notes.dart`)
     says between when they ascend, right after the previous when not,
     and names the same page.
2. **`_inOrder` is gone: a drop whose two neighbours a redraw put out of
   order mid-drag sends them as the person saw them.**
   - `mobile/test/notes/list/card_drag_test.dart`, "two neighbours no
     longer in order are named as the person saw them": seen
     `d e f g h`, f dropped between d and e, now `e d f g h`; expects
     `CardMove(f, d, e)`. Run against the base drag code (the base
     `card_drag.dart` checked out over the change, then put back), it
     fails: `Expected: <CardMove(f, d, e)> Actual: <CardMove(f, d, g)>`.
     Passes on the branch.
   - The grep above: no `_inOrder` under `mobile/`.
3. **What the person sees is unchanged: such a card is held at the gap,
   and drawn after the answer, right after the previous card the person
   saw.**
   - `mobile/test/notes/list/notes_list_drag_test.dart`, group "a
     redraw that lands mid-drag", "a card dropped between two
     neighbours a redraw swapped stands right after the previous one the
     person saw". Seen `d e f g h`; another device's redraw, out at the
     lift and landing mid-drag, makes the section `e d f g h`; h is
     dropped where the person saw the gap between d and e. With the
     move's answer withheld, e, d and h are drawn at the first three
     slots, h right after d; after the answer the same; one move is
     sent. The fixture keeps h away from the slot after d before the
     drop (it is last), so a wrong landing shows.
   - Passes against the base code too, as it should: the view is
     unchanged.
   - Fails under a mutation: `moveAcross` returning `moveIn(now)`, which
     reads the drop's index in the redrawn section. Output: `Expected:
     <Offset(200.0, 56.0)> Actual: <Offset(0.0, 136.0)>` at the held
     check of d (h landed after e, before d). Reverted.

## Changes

| File | What it does now |
| --- | --- |
| `mobile/lib/notes/list/drag/card_drag.dart` | `moveAcross` returns the two kept neighbours as seen; `_inOrder` removed; `CardMove`, `moveIn` and `moveAcross` docs state the core's rule for the pair |
| `mobile/test/notes/list/card_drag_test.dart` | The out-of-order unit test expects the pair as the person saw it |
| `mobile/test/notes/list/notes_list_drag_test.dart` | One widget test: a swap mid-drag, the card held and drawn right after the previous card the person saw, one move |
| `mobile/doc/architecture/notes-list.md` | The trap's two passages, same heading and `binds` |
| `mobile/doc/slices/list/list.md` | The section rule's reason |
| `mobile/lib/core/core_notes.dart` | The `moveNote` doc states the core's rule for the pair (added in review round 2, approved by the lead) |

## Tests

| Check | Result |
| --- | --- |
| `cd mobile && fvm dart format .` | Clean at the final tree (0 changed) |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | All tests passed, 2296 |
| `cairn arch check` | No findings |

No device step (lead's brief).

## Documentation

- Changed: the trap's two passages in `notes-list.md`, the rule in
  `list.md`, the three doc comments in `card_drag.dart`, the `moveNote`
  doc in `core_notes.dart`.
- Left alone: the trap's heading and `binds`, every other section of
  `notes-list.md`, `masonry_section.dart`'s `_dropped` doc (still true),
  the core's `application-api.md` (correct as it is), every ADR.
- Wording beyond the plan's defaults, same claims: `moveIn`'s doc and
  `list.md` also state the rule (between, or right after the previous),
  and `CardMove`'s doc and `list.md` name `application-api.md`, so each
  place the first criterion lists says what the core does.

## Follow-up

None.
