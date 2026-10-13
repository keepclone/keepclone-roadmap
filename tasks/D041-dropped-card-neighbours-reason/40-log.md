# Log — D041

- 2026-10-13 prepared from main d7065f1f under a lead. Row 2 (after an out-of-order drop the card stands right after the previous note in the account's whole order, which differs from today only against notes the view hides) is read by the lead as B077's settled rule reaching the shell, not a product change; open to veto.

## Execution

Executed under a lead from main a3fd0a86 (the plan was written at d7065f1f; B184, B185 and T103 landed between, none in the notes list). The lead took over: `roady task start`, `roady task review`, the store commit. The code commit is on the task branch, with the maintainer's permission passed on by the lead.

Plan assumptions, checked at a3fd0a86 before the first edit; all five held:

- `_inOrder` called only from `moveAcross`: held. `grep -rn _inOrder mobile/` found the call at `card_drag.dart:167` and the definition, nothing else.
- `moveAcross` called only from `masonry_section.dart:348` (`_dropped`), which holds `move.appliedTo(ids)`: held, same grep and a read of `_dropped`.
- The only out-of-order test is `card_drag_test.dart:149`, no widget test drives one: held. Every test in `notes_list_drag_test.dart`'s "a redraw that lands mid-drag" group changes the section by a pin.
- The fake `_Keep._move` (`notes_list_drag_test.dart:151`) puts a note after its previous; a test can reorder `keep.notes` and raise `changedElsewhere()` with windows withheld: held, read.
- "does not check" / "without checking" about `MoveNote` only at the Analysis places: held. `rg -U "not\s+check|without\s+checking"` over `mobile/` (multi-line, so a wrapped phrase is caught) found those four and only unrelated "is not checked" lines in other tests and `slices/core/core.md`.

Wording tightened beyond the plan's defaults, same claims: the `moveIn` doc and `list.md` also say what the core does with the pair (between, or right after the previous when not ascending), and `CardMove`'s doc and `list.md` also name `core/doc/architecture/application-api.md`. The plan's defaults for those two places did not state the rule the acceptance criterion asks each of them to state.

Widget test mutation: `moveAcross` returning `moveIn(now)` (reading the drop's index in the redrawn section) sends `(h, e, d)`, and the test fails at the held check (d drawn at the slot h should take).
- 2026-10-13 review round 1 at ba3edd92: exit back, 2 findings (notes-list.md:629-631 overclaims where a card lands when the pair ascends, softer in list.md:76-77 and card_drag.dart:188-189; the moveIn doc does not name application-api.md), no RFC; the reviewer ran the base check, the executor's mutation and two of its own, and agrees with row 2 (one rare edge: a hidden twin of the previous card is re-ranked and counts as an edit, U023 territory, not a blocker). Noticed: core_notes.dart:104 moveNote doc half-true; the lead folds it into round 2.

## Review round 2

- Finding 1: the trap now says the last pinned card, named as previous, puts the card after every other card ranked below it, "which can be anywhere in Others; the head only when no card there is ranked below it" (the reviewer's wording). `list.md` and the `moveIn` doc say "can land" for "would land".
- Finding 2: the `moveIn` doc names `core/doc/architecture/application-api.md`.
- Lead-approved addition: `mobile/lib/core/core_notes.dart`, the `moveNote` doc, now says between the two when they ascend, right after the previous when they do not, and names `application-api.md`. It was half-true once out-of-order pairs are sent as seen.
- Folded into the one commit (`git reset --soft a3fd0a86`, same message): tip ee640e40.
- 2026-10-13 review round 2 at ee640e40: exit accept, 0 findings, no RFC; the reviewer read every reworded sentence against move_between and move_after and ran the gates (2296 passed).
