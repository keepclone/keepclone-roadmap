# Outline an uncoloured note in light mode too

# Abstract

`F121` outlines an uncoloured note in dark only. In light the card is
`#FCF2E5` on a `#FFF8F2` ground and relies on the `Card` shadow; Keep
draws a hairline round a Default note in both modes.

# Context

```yaml
mobile/lib/notes/list/widgets/note_card.dart:246-258  _side: a line
  only for fill == null in dark; "in light the card's shadow sets it off"
mobile/lib/app_theme.dart:13-15, :22   darkHairline, dark only
mobile/test/notes/list/note_card_hairline_test.dart:14
  (Brightness.light, null, false) — light pinned as not outlined
mobile/doc/architecture/settings.md:126  the trap for the dark case
F121's f121_palette.py:27-28  light: ground #FFF8F2, card #FCF2E5,
                              outlineVariant #D0C5B4
```

The old client drew no hairline in either mode (its border is the
selection's, `frontend/.../notes_list/widgets/note_card.dart:355-362`).
It sits in v2 after `F121` all the same: `F121` outlined dark, and this
finishes that choice rather than adding a feature the old client lacked.

**Preparation shows the maintainer a rendered picture** of light cards
with and without the hairline (`#D0C5B4`, or a lighter step) to veto.

Open: does the shadow stay once the line is drawn?

# Goal

An uncoloured note reads as a card in light as it does in dark.

# Acceptance Criteria

- `_side` draws the chosen hairline for an uncoloured note in both
  modes; a coloured note none; selection wins. Comment, `settings.md` agree.
- `note_card_hairline_test.dart`'s light row turns to outlined, red first.
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

`F121`'s `50-result.md` and palette; the lines above at `8b8dcf1`.
