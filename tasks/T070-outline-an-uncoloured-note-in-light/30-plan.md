# Plan — T070

## Analysis

- `NoteCard._side` (`note_card.dart:246-258`): selected → `primary`,
  2 dp; else `fill == null` **and dark** → `outlineVariant`; else none.
  `Card` leaves `elevation` to M3 (1), so every card has a shadow.
- `AppTheme.dark` lays `darkHairline` over `outlineVariant`; `light` is
  the bare seed (`outlineVariant` `#D0C5B4`). Stroke and elevation are
  paint, not layout: `NoteCardGeometry` and the metrics do not move.

## Strategy

Drop the brightness condition from `_side`; give an uncoloured card
`elevation: 0`; name `lightHairline` (`#D0C5B4`, the seed's own) and lay
it over light's `outlineVariant` exactly as dark does, so a later swap
is one line and nothing else in light moves (the markup toolbar's group
divider also reads `outlineVariant`). Rejected: line + shadow (row B,
reads doubled); every card flat (row D, Keep's own, but restyles
coloured cards the task is not about).

## Open to veto (from `t070-light-hairline.png`, rows A-F)

| Fork | Default | Alternative |
|---|---|---|
| Line colour | `#D0C5B4`, `outlineVariant` (rows B-D) | `#E2D9CC`, `surfaceDim`, lighter, nearer Keep's weight (E, F); then `lightHairline` differs from the seed and moves the toolbar divider in light |
| Shadow on Default | replaced: elevation 0, both modes (C) | joins (B); every card flat, Keep (D) |
| Selected border | wins over the hairline | — |

## Checklist

- [ ] Baseline green; tests (below) first, each seen red today.
- [ ] `app_theme.dart`: `lightHairline`, laid over light; the class doc
      names it beside `darkHairline`.
- [ ] `note_card.dart`: `_side` without the brightness test; elevation 0
      for `fill == null`; `_side`'s doc says both modes, no shadow.
- [ ] `settings.md` trap: keep the heading (dark is still the surprise);
      the "in dark only … shadow" paragraph says both modes, no shadow.
- [ ] Done gate.

## Load-bearing tests (`note_card_hairline_test.dart`, on `AppTheme`)

| Claim | Mutation a reviewer repeats |
|---|---|
| uncoloured in light: side is `AppTheme.lightHairline`, solid | restore `&& brightness == dark` in `_side` |
| coloured, light and dark: no side, default elevation | drop `fill == null` from `_side` / the elevation |
| uncoloured: elevation 0 | remove the `elevation:` argument |
| selected uncoloured: `primary`, 2 dp, not the hairline | move the `selected` branch below the hairline |
| F121's row: uncoloured in dark is `darkHairline` | unchanged; must stay green |

## Boundaries

- Source: `note_card.dart` (`_side`, the `Card`'s elevation) and
  `app_theme.dart`'s tokens. Nothing else in `lib/`.
- Also changed: the hairline test and the `settings.md` trap section —
  the docs and pins of this behaviour, no others.
- Untouched: `NoteCardGeometry`, the metrics, corner, selected width,
  `surfaceTintColor`, `note_palette.dart`, `floating_card.dart`, ground.

## Definition of done

```sh
cd mobile && fvm dart format .      # no changes
cd mobile && fvm flutter analyze    # no issues
cd mobile && fvm flutter test       # all green
```

Risk: another test pinning a light card's side or elevation turns red;
change it only where it pins this behaviour.
