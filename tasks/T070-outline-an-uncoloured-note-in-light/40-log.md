# Log — T070

## Baseline (628429a, before the first edit)

```text
cd mobile && fvm dart format .    Formatted 172 files (0 changed)
cd mobile && fvm flutter analyze  No issues found!
cd mobile && fvm flutter test     +1073: All tests passed!
```

## Red first

`AppTheme.lightHairline` went in first: laid over light's
`outlineVariant` at the seed's own value it changes no pixel, and the
test has to name it to compile. The rewritten
`note_card_hairline_test.dart` (on `AppTheme.light` / `AppTheme.dark`,
not a bare seed) against the unchanged card:

```text
an uncoloured note in light is outlined in the hairline [E]
  Expected: <BorderStyle.solid>  Actual: <BorderStyle.none>
an uncoloured note in light casts no shadow [E]   Expected <0.0> Actual <null>
an uncoloured note in dark casts no shadow [E]    Expected <0.0> Actual <null>
+5 -3
```

F121's row (`an uncoloured note in dark is outlined in the hairline`,
now pinned to `AppTheme.darkHairline`, not just "solid") was green
before and after.

## Mutations (each applied to the finished `note_card.dart`, then restored)

| Mutation | Red |
|---|---|
| `_side`: `if (fill == null && scheme.brightness == Brightness.dark)` restored | an uncoloured note in light is outlined in the hairline |
| `_side`: `fill == null` dropped (hairline returned unconditionally) | a coloured note in light / in dark is not outlined and keeps its shadow |
| `_elevation`: `fill == null` dropped (`=> 0`) | a coloured note in light / in dark is not outlined and keeps its shadow |
| `elevation: _elevation(fill),` removed from the `Card` | an uncoloured note in light / in dark casts no shadow |
| `selected` branch moved below the hairline in `_side` | a selected uncoloured note in light / in dark wears the selection, not the hairline |

## Notes

- The plan's "open to veto" defaults are taken as written (row C).
- No other test pinned a card's side or elevation; the Risk did not fire.
- A selected uncoloured card is flat too (elevation follows the fill,
  not the selection); a selected coloured card keeps its shadow.
