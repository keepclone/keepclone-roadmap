# Plan — T073

## Analysis

```yaml
mobile, main at eeb7e5d:
  lib/notes/list/widgets/note_card.dart:
    _side (:252-258): selected -> primary, 2 dp; uncoloured ->
      outlineVariant, 1 dp; coloured -> none
    _elevation (:263): 0 uncoloured, null (Material's 1 dp shadow)
      coloured. Card's surfaceTintColor is cleared, so elevation is
      shadow only, never a tint
    one NoteCard for every list: masonry_section.dart:204 (notes,
      archive, labels), trash_view.dart:216 (trash), and the copy in
      the hand
  lib/notes/list/masonry_section.dart:283-300 _float: the copy in the
    hand is NoteCard(selected: true) handed to FloatingCard
  lib/notes/list/drag/floating_card.dart: an OverlayEntry with the card
    under IgnorePointer, positioned; draws nothing of its own. release()
    (:414) removes it on a drop (:344), a cancel (:361-364) and :107
  lib/notes/editor/drag/dragging_row.dart:164-189 RowInHand: the
    checklist row in the hand (F132): elevation 6; shadowColor
    colours.shadow in light, onSurface at 35 % in dark ("a halo")
  lib/app_theme.dart: no CardTheme; nothing else sets a card's elevation
  test/notes/list/note_card_hairline_test.dart: pins "a coloured note ...
    keeps its shadow" (elevation null); the other rows stay true
  test/notes/list/notes_list_drag_test.dart: the drag group "while a
    card is in the hand"; finds a list card through CustomScrollView,
    so the copy on the overlay is told apart the same way
docs:
  doc/architecture/settings.md:142-150 (trap "An uncoloured note
    disappears into a dark ground"): "A coloured note ... keeps the
    card's shadow"
  doc/architecture/notes-list.md:339-341: "the selected border, solid,
    no shadow of its own"
slices: the list slice may not reach dragging_row.dart (cairn context),
  so RowInHand's numbers cannot be imported from the list
flutter_test: AutomatedTestWidgetsFlutterBinding sets
  debugDisableShadows = true for every test (flutter_test binding.dart:
  1933), so a rendered frame shows no real shadow unless the frame test
  turns it off for itself
```

## Implementation Strategy

`NoteCard` draws every card flat: `elevation: 0` whatever the fill.
It gains one flag for the copy in the hand (working name `inHand`,
default false). With it set, the card is lifted: elevation 6, and the
shadow colour `RowInHand` uses (the scheme's `shadow` in light,
`onSurface` at 35 % in dark), so a card and a checklist row in the
hand read as the same act. `_float` sets the flag and keeps
`selected: true`. The hairline and the selected border do not change.
The shadow is paint, so `NoteCardGeometry` and the metrics do not
move, and the copy is removed at the drop and the cancel as today.

The two numbers live on `NoteCard` beside the corner and the selected
width, and their doc names `RowInHand` as the look they match: the
list slice cannot reach the editor's drag file.

**Rendering step (for the maintainer, before review).** Right after
the `NoteCard` change, a scratch widget test (not committed) renders
frames into the executor's scratchpad under `T073-frames/`, light and
dark, at a phone width with Roboto and the app's theme:

```text
rest       a row of four cards on the list's ground: Default,
           Chalk, Coral, and a selected Default. All flat
in hand    the list mid-drag: the card in the hand (one Default,
           one Coral) over the list, its slot empty, the other
           cards flat
```

The frames and the scratch test's path go into `40-log.md` at once and
lead `50-result.md`, so the lead can put them to the maintainer before
a review round. The executor goes on with the tests and the docs
meanwhile; it does not wait.

Rejected on the way:

- **A shadow drawn by `FloatingCard`** (a `Material` or `PhysicalModel`
  round the copy). The card has a 4 dp margin and a 12 dp corner that
  only `NoteCard` knows; a wrapper would shadow the margin box with
  the wrong shape.
- **Sharing `RowInHand`'s constants** through a new shared file or
  `app_theme.dart`. It touches F132's editor drag for two numbers;
  named in V4.
- **Material's default elevation (1) for the card in hand.** At 1 dp
  the lift barely reads, and it is the shadow the maintainer asked to
  take off the list.

## Files to Modify

```yaml
mobile/lib/notes/list/widgets/note_card.dart:
  every card elevation 0; the in-hand flag, its elevation and shadow
  colour; _side, _elevation and the class docs say the new rule
mobile/lib/notes/list/masonry_section.dart:
  _float sets the flag; its doc comment says the copy is lifted
mobile/test/notes/list/note_card_hairline_test.dart:
  a coloured note is flat; the card in hand has the shadow, per
  brightness
mobile/test/notes/list/notes_list_drag_test.dart:
  during a drag the copy in the hand has the shadow and no card in the
  list has one; after the drop and after a cancel, no card has one
mobile/doc/architecture/settings.md:
  the trap's paragraph: every card flat, both modes; the card in the
  hand is the one with a shadow
mobile/doc/architecture/notes-list.md:
  the lift: the copy wears the selected border and a shadow
```

## Task Checklist

- [ ] Baseline: `fvm flutter analyze` and `fvm flutter test`, before any
      edit.
- [ ] The tests below; see each go red today for the reason it names.
- [ ] `NoteCard`: flat, the in-hand flag; `_float` sets it.
- [ ] Render the frames (above) into the scratchpad; write their paths
      into `40-log.md`.
- [ ] The tests go green; apply each mutation below; each goes red.
- [ ] `settings.md`, `notes-list.md`; grep the diff and the two docs for
      "keeps its shadow", "keeps the card's shadow" and "no shadow of
      its own" left behind.
- [ ] The done gate.

## Load-bearing tests (the claim; the mechanism is the executor's)

| claim | mutation that must turn it red |
| --- | --- |
| a coloured card in light and in dark is flat | put back `fill == null ? 0 : null` |
| an uncoloured card is flat and keeps its hairline | give it the in-hand elevation; drop its side |
| a selected card is flat and wears the selection | give a selected card the in-hand elevation |
| the card in the hand has the in-hand elevation, in light and in dark | drop the flag from `_float` |
| in dark the in-hand shadow is the halo, not the scheme's black | use `colours.shadow` in both modes |
| while a card is in the hand, no card in the list has a shadow | set the flag from `selected` rather than from `_float` |
| after the drop, and after a cancel, no card on screen has a shadow | leave the overlay entry in place on `release()` |

## Boundaries

- `lib/`: `note_card.dart` and `masonry_section.dart`'s `_float` only.
- Untouched: `NoteCardGeometry` and the metrics (height is unchanged),
  `_side`'s logic (hairline and selected border as they are; its doc
  may change), `lightHairline`
  and `darkHairline`, `note_palette.dart`, `surfaceTintColor`,
  `floating_card.dart`, `settling_card.dart`, `card_drag.dart`, the
  trash view, and `RowInHand` and the rest of the editor's drag.
- The frame test and its PNGs stay in the scratchpad; nothing under
  `mobile/` gains a golden file or a font.
- Other tests change only where they pin a card's elevation.
- Never commit, never push.

## Definition of done

```sh
cd mobile && fvm dart format .      # 0 changed
cd mobile && fvm flutter analyze    # no issues
cd mobile && fvm flutter test       # all green
grep -n "? 0 : null" mobile/lib/notes/list/widgets/note_card.dart
                                    # nothing
grep -rn "keeps the card's shadow\|no shadow of its own" \
  mobile/doc/architecture/settings.md \
  mobile/doc/architecture/notes-list.md          # nothing
git diff --stat -- mobile/lib/notes/editor mobile/lib/app_theme.dart \
  mobile/lib/notes/list/drag mobile/lib/notes/list/trash_view.dart
                                    # empty
ls <scratchpad>/T073-frames/*.png   # light and dark: rest, in hand
```

## Open to veto

The maintainer settled row D and the shadow in the hand. The defaults
below were taken while the maintainer was away; the frames show each.

| # | default taken | the other way |
| --- | --- | --- |
| V1 | an uncoloured card keeps its hairline (row D as rendered) | no hairline: nothing sets a Default card off in light but its fill |
| V2 | the card in the hand keeps the selected border, solid, with the shadow | shadow only; the border belongs to the selection, which the drag ends |
| V3 | the in-hand shadow is `RowInHand`'s: elevation 6, the halo in dark | a stronger lift (8-12), or the scheme's black shadow in dark too |
| V4 | `NoteCard` states the two numbers and names `RowInHand` in its doc | one shared pair of tokens that both drags read (touches F132's file) |
| V5 | the trash's cards, which cannot be dragged, are flat like every other | — |

## Risks

- **A frame renders no shadow at all.** The test binding turns shadows
  off for every test; the frame test has to turn them on for itself and
  set them back before it ends, or the test framework reports a changed
  debug variable. A frame without a shadow is not evidence.
- **Text in a frame is boxes.** A widget test draws Ahem unless Roboto
  is loaded into it; the fonts are on this machine under
  `/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/`.
- **The halo is too faint in dark**, as F132's result flagged for the
  row; the dark frame is what shows it, and V3 is the answer.
