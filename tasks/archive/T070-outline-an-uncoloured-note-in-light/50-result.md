# Result — T070

## Commit

```text
feat(notes): outline an uncoloured note in light too, and drop its shadow

In light an uncoloured card was #FCF2E5 on #FFF8F2 and relied on the
card's shadow; Keep draws a hairline round a Default note in both modes
and no shadow. The hairline is the light seed's outlineVariant, named
AppTheme.lightHairline beside darkHairline; coloured cards keep their
shadow and the selection's border still wins.

Closes T070
```

## Summary

Row C of `t070-light-hairline.png`, the plan's defaults: an uncoloured
card is outlined in `outlineVariant` (`#D0C5B4` light, `#4D4639` dark)
and flat, in both brightnesses; a coloured card is unoutlined with
Material's default elevation; a selected card wears `primary`, 2 dp.
Stroke and elevation are paint, so `NoteCardGeometry` and the metrics
do not move. A veto of the line colour is the one `lightHairline`
constant.

## Changes

- `mobile/lib/app_theme.dart` — `lightHairline` (`#D0C5B4`), laid over
  light's `outlineVariant`; the class doc names both hairlines.
- `mobile/lib/notes/list/widgets/note_card.dart` — `_side` outlines any
  uncoloured card; `_elevation` makes it flat; docs say both modes.
- `mobile/test/notes/list/note_card_hairline_test.dart` — on `AppTheme`,
  per brightness: uncoloured outlined in its hairline, uncoloured flat,
  coloured unoutlined with default elevation, selected wears the
  selection.
- `mobile/doc/architecture/settings.md` — the trap's paragraph says
  both modes, no shadow, and names `lightHairline`; heading kept.

## Tests

`fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
`fvm flutter test` all green (1078, baseline 1073). Each load-bearing
test seen red first; mutations in `40-log.md`. Not looked at on a
device.

## Documentation

`settings.md` trap updated; its heading (dark is still the surprise)
left as it was.

## Follow-up

None.
