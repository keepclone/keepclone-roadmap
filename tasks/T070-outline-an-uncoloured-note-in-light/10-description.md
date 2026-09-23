# Outline an uncoloured note in light mode too

# Abstract

`F121` outlines an uncoloured note in dark only. In light the card is
`#FCF2E5` on a `#FFF8F2` ground and relies on the `Card` shadow; Keep
draws a hairline round a Default note in both modes, and no shadow.

# Context

```yaml
mobile/lib/notes/list/widgets/note_card.dart:246-258  _side: a line
  only for fill == null in dark; "in light the card's shadow sets it off"
mobile/lib/app_theme.dart:13-15, :22   darkHairline, dark only
mobile/test/notes/list/note_card_hairline_test.dart:14
  (Brightness.light, null, false) — light pinned as not outlined
mobile/doc/architecture/settings.md:126  the trap for the dark case
light scheme (fromSeed amber, pinned SDK): outlineVariant #D0C5B4,
  surfaceDim #E2D9CC; Card elevation 1 (M3 default)
```

The old client drew no hairline in either mode (its border is the
selection's, `frontend/.../notes_list/widgets/note_card.dart:355-362`).
It sits in v2 after `F121` all the same: `F121` outlined dark, and this
finishes that choice rather than adding a feature the old client lacked.

The maintainer chooses from `t070-light-hairline.png` beside the plan
(rows A-F; `t070_light_hairline.py` renders it). The defaults below are
row C, open to veto in `30-plan.md`:

- the line is the light scheme's own `outlineVariant`, `#D0C5B4`, named
  `AppTheme.lightHairline` beside `darkHairline`;
- it **replaces** the shadow on an uncoloured card (elevation 0, both
  modes); a coloured card keeps the default shadow;
- the selected border (`F118`) still wins over the hairline.

# Goal

An uncoloured note reads as a card in light as it does in dark: one
hairline, no shadow, in both modes.

# Acceptance Criteria

- An uncoloured card is outlined in `outlineVariant` in light and in
  dark, and that is `AppTheme.lightHairline` / `darkHairline`.
- A coloured card is not outlined, in either mode, and keeps its shadow.
- An uncoloured card has no shadow; a selected card of either kind wears
  the selection's border, not the hairline.
- `note_card_hairline_test.dart`'s light row turns to outlined, red
  first; the doc comments on `_side` and `AppTheme`, and the
  `settings.md` trap, say both modes.
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

`F121`'s `50-result.md` and palette; the lines above at `628429a`;
`t070-light-hairline.png`.
