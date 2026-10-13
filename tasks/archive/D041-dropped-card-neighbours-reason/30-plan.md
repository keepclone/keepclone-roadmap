# Plan: D041

## Open to veto

Prepared under a lead with the maintainer away. Each row is a default
taken; any one can be reversed before `ready`.

| # | Point | Default taken | Why |
| --- | --- | --- | --- |
| 1 | `_inOrder`: keep with a true comment, or remove | Remove it | It repeats B077's rule in the shell (P001 r3). In the section the person sees, the card lands right after the previous card either way, and the held order reads the previous first either way |
| 2 | Where the card stands against notes the view hides (archived, trashed, the other section) after an out-of-order drop | Right after the previous in the whole account (the core's rule), no longer between the previous and the section's next card | Not visible in the view the drop was made in; it is B077's settled answer |
| 3 | Scope of the wording fix | Four places, not three: also `doc/slices/list/list.md:72-75` and `CardMove`'s doc (`card_drag.dart:8-9`), which say the same wrong or half-true thing | Same claim, same files' subject; leaving them keeps the wrong reason alive |
| 4 | The unit test of the out-of-order case | Rewritten, not deleted: it states the pair is sent as the person saw it | Keeps the case named in the unit suite; the guard of what the person sees is a new widget test |
| 5 | A widget test for the landing | Added, in `notes_list_drag_test.dart`'s "a redraw that lands mid-drag" group | No widget test drives an out-of-order pair today |
| 6 | The trap | Corrected in place, same heading, same `binds` | The rule it names still holds; only its reason changes |
| 7 | Task id and commit type | Keeps id `D041` (ids are minted, not renamed); commit `refactor(notes): ...` with `Closes D041` | The description's "then this is a T task" cannot be done by renaming |

No SIGNAL.

## Analysis

What the core does with the pair (B077), read at d7065f1f:

```yaml
core/crates/keepclone-core/src/account/notes.rs:1119-1139 move_between:
  previous ranked, next not ranked above it (lower, equal, unplaced):
    move_after -> right after previous in the account's whole manual
    order, before whatever follows it there; a tie is re-ranked (D16)
  previous unplaced, or no previous and next unplaced:
    place_among_unplaced -> after previous first, else before next
  otherwise: a rank strictly between the two
core/doc/architecture/application-api.md:166-187 says the same
core test: tests/application.rs:1413
  a_drop_between_neighbours_out_of_order_lands_after_the_previous
```

What the shell does, and says:

```yaml
mobile/lib/notes/list/drag/card_drag.dart:
  :5-9    CardMove doc: "places the note between them" - true only while
          the two ascend
  :145-168 moveAcross: neighbours as seen, each replaced by the nearest
          card still in `now`; then _inOrder
  :178-193 _inOrder: when previous stands after next in `now`, next
          becomes the card after previous in `now`, or null at the end.
          Doc: "the core does not check the order it is given" - wrong
  :195-202 moveIn doc: "The core does not check that the two it is
          given are in order" - wrong; the section rule it justifies
          still holds
mobile/lib/notes/list/masonry_section.dart:340-356 _dropped:
  move = moveAcross(seen, now); held = move.appliedTo(now ids)
  appliedTo (card_drag.dart:37-50) puts the card after previous first
mobile/doc/architecture/notes-list.md:
  :623-628 trap "A drop's neighbours come from the card's own section":
          "does not check that they are in order" - wrong
  :639-640 "If the two kept are out of order ... the next becomes the
          card after the previous there" - describes _inOrder
mobile/doc/slices/list/list.md:72-75:
  "The core ranks between the two it is given without checking their
  order" - wrong
```

Why `_inOrder` is a copy and nothing more. `_inOrder` only acts when
both neighbours are non-null and the previous stands after the next in
`now`. That is the case the core calls "does not ascend". For each
outcome:

```text
OD  one drop, seen [d e f g h], h dropped between d and e;
    a redraw mid-drag made the section [e d f g h]

                     sent        core does            card in section
 with _inOrder       (h, d, f)   rank between d, f    e d h f g
 without             (h, d, e)   move_after(d)        e d h f g
 held until answer   appliedTo reads previous d first: e d h f g (both)
```

When `previous` is the section's last card, `_inOrder` sends a null
next; the core then ranks above the previous, and the card is last in
the section either way. Unplaced neighbours take the core's
`place_among_unplaced`, which reads the previous first whatever the
next. The one difference is where the card stands against notes this
section does not show (veto row 2).

The section rule still holds, for a corrected reason. Pinned and
Others are two runs of one rank order, interleaved. With the last
pinned card named as previous of a card dropped at the head of Others,
the core puts the card after every other card ranked below that pinned
card: between the two if they ascend, right after it if not. Either way
it can be anywhere in Others.

The corrected words, as the default (the executor may tighten them,
not change what they claim):

```yaml
notes-list.md:623-628 becomes: >-
  `MoveNote` places the note against the two notes it is given, in the
  account's one manual order: between them when they ascend, right
  after the previous when they do not
  (`core/doc/architecture/application-api.md`, "A MoveNote whose
  neighbours do not ascend lands after the previous"). Pinned and
  Others are two runs of that one order, interleaved, so the last
  pinned card bounds nothing in Others: named as the `previous` of a
  card dropped at the head of Others, it puts the card after every
  other card ranked below it — anywhere in Others, not at its head.
notes-list.md:639-642 becomes: >-
  (`CardDrag.moveAcross`). Two kept that the redraw put out of order
  are sent as the person saw them: the core lands the note right after
  the previous, where it was dropped. A pair that a card arriving
  between them made non-adjacent is sent as it is too, since the core
  ranks between the two whatever lies between them.
list.md:72-75 becomes: >-
  **A drop names neighbours from its own section.** The core places
  the note against the two it is given in the account's one order, in
  which Pinned and Others interleave, so a neighbour from across the
  pinned boundary would land the card where nobody dropped it; a drag
  never pins or unpins either.
CardMove doc :8-9 becomes: >-
  The shell names neighbours and nothing else: the core reads what the
  two carry and places the note between them, or right after the
  previous when they do not ascend (ADR-0015).
moveIn doc :198-202 becomes: >-
  The neighbours come from [sectionIds] and nowhere else, `null` at
  the section's ends. Pinned and Others interleave in the one order the
  core places the note in, so a neighbour from across the pinned
  boundary would land it away from where it was dropped
  (`mobile/doc/architecture/notes-list.md`).
moveAcross doc gains: >-
  Two kept that are no longer in that order in [now] are named as they
  are: the core lands the note right after the previous.
```

## Implementation Strategy

Docs, comments and one code change under `mobile/lib/`. No core,
message or binding change.

- `moveAcross` returns `CardMove(noteId, previous, next)` from the two
  `_nearest` results; `_inOrder` and its doc go.
- The wording above replaces the wrong sentences in place.
- The unit test of the out-of-order case states the new claim; one
  widget test guards what the person sees.

Rejected on the way:

- **Keep `_inOrder` with a true comment.** It would need a reason only
  the shell has, and it has none: the core lands the pair where
  `_inOrder` would, in every case the view shows.
- **Drop the section rule too.** It still decides something: a card
  across the boundary is not a neighbour in this section's order.
- **Move the section rule into the core.** The core does not know
  which section the person dropped in; naming neighbours is input.

## Files to Modify

| File | Why |
| --- | --- |
| `mobile/lib/notes/list/drag/card_drag.dart` | Remove `_inOrder`; `moveAcross` returns the pair as kept; correct the `CardMove`, `moveIn` and `moveAcross` docs |
| `mobile/test/notes/list/card_drag_test.dart` | The out-of-order unit test (:149-160) states the pair is sent as seen |
| `mobile/test/notes/list/notes_list_drag_test.dart` | One widget test: a redraw mid-drag puts the two neighbours out of order, and the card is held, and drawn after the answer, right after the previous card the person saw |
| `mobile/doc/architecture/notes-list.md` | Trap text :623-628 and :639-642 |
| `mobile/doc/slices/list/list.md` | :72-75 |

## Task Checklist

1. Check the assumptions below against the tree.
2. Widget test first, against the code as it is: it should pass, since
   what the person sees does not change. Then confirm it can fail by a
   mutation of the executor's choice to the drop's result, reverted.
3. Remove `_inOrder`; `moveAcross` returns the kept pair.
4. Rewrite the unit test's claim and expectation: the two neighbours
   no longer in order are named as the person saw them.
5. Correct the `CardMove`, `moveIn` and `moveAcross` docs.
6. Correct `notes-list.md` and `list.md`.
7. Grep `mobile/` for "not check" and for `_inOrder`; none should be
   left about the drop.
8. Run the Definition of done's commands.

Claims the tests carry:

- unit: two neighbours that a redraw put out of order are named as the
  person saw them (previous and next unchanged).
- widget: with a redraw mid-drag that put the previous neighbour after
  the next, the card is held at the gap right after the previous card
  the person saw, and stands there after the answer; one move is sent.
- every other test in `card_drag_test.dart` and
  `notes_list_drag_test.dart` passes unchanged.

## Boundaries

- **Nothing under `core/`**, no `Command`/`Reply` change, no binding
  regeneration, nothing in `mobile/packages/keepclone_core/`. The core's
  rule and its doc (`application-api.md`) are correct as they are.
- **Do not touch the section rule.** `moveIn` still names neighbours
  from its own section only, `null` at its ends; only its doc changes.
- **Do not change** `_nearest`, `previewOrder`, `appliedTo`,
  `towardsPreviewIndex`, `masonry_section.dart` or
  `layout/masonry_layout.dart`. The held order and the skipping of a
  card that left must behave as now.
- **No change to what is sent** for any drop whose neighbours are in
  order, or that names a null neighbour: every existing test but the
  one out-of-order unit test stays as it is.
- **In `notes-list.md`, only the trap's two passages**; its heading and
  `binds` stay. No other section of the page, and no ADR.
- `frontend/` is not touched.

## Definition of done

Product checks:

```sh
cd mobile && fvm dart format .
```

```sh
cd mobile && fvm flutter analyze
```

```sh
cd mobile && fvm flutter test
```

```sh
cairn arch check
```

Assumptions about the tree at d7065f1f:

- `_inOrder` is called only from `moveAcross` (`card_drag.dart:167`).
- `moveAcross` is called only from `masonry_section.dart:348`
  (`_dropped`), which holds `move.appliedTo(ids)` until the answer.
- The only test of an out-of-order pair is `card_drag_test.dart:149`;
  no widget test drives one.
- The drag test's fake `_Keep._move` (`notes_list_drag_test.dart:151`)
  puts a note after its previous neighbour, as the core does with a
  pair that does not ascend, and a test can reorder `keep.notes` and
  raise `changedElsewhere()` while windows are withheld, as the group
  "a redraw that lands mid-drag" already does for a pin.
- "does not check" / "without checking" about `MoveNote` appears under
  `mobile/` only at the places in Analysis.

## Risks

- **A widget test that cannot fail.** If the dragged card already sits
  right after the previous card in the redrawn section, the held order
  equals the drawn one and nothing distinguishes a wrong landing. The
  card must move for the test to mean anything.
- **The core does more work on such a drop.** `move_after` reads every
  note ("Reads every note, so only a move whose neighbours do not
  ascend asks for it"). It happens only on a drop raced by a redraw
  that reordered the pair; nothing a person would notice.
- **Line numbers drift.** They are at d7065f1f; find the passages by
  their words.
