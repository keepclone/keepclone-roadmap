# Result

## Commit

```
fix(editor): let the drawn parent read as a reference, not a live line

The copy of a parent above a ticked child was drawn at full strength, so
a section of dimmed ticked lines was headed by the brightest, most
actionable-looking row on the screen — and it is the one row that answers
nothing: no handle, no tap, not in the document.

It now carries its own dim, 0.38, over the whole row so the box steps
back with the words the way a ticked row's does. A figure of its own
rather than checkedLineOpacity, because level with the ticked lines is
not below them, and no opacity that clears 4.5:1 is below them either.
The row is exempt from that bar, and the reason sits on the constant a
later pass would have to edit.

Closes B028
```

## Summary

`DuplicatedParentLine` draws the copy of a parent whose child has sunk
into the checked section. Everything else in that section is dimmed to
`AppTheme.checkedLineOpacity`; the copy took no dim at all, so it read as
the live line of the group while being the only row on screen that
answers nothing.

The copy now has its own strength, `DuplicatedParentLine.opacity = 0.38`,
applied as one `Opacity` over the whole row — inside the `Semantics`, so
the label, `IgnorePointer` and `InertToTheEditor` all stay outermost and
unchanged. 0.38 is Material's disabled strength and is deliberately below
any value that could hold 4.5:1: the two rules do not both fit, and the
maintainer's decision on record is that this row is exempt. The whole of
that reasoning — including what a dark coloured note does to it, and why
the figure is not in `AppTheme` — is the constant's doc comment, and is
written nowhere else.

A reviewer should look at two things: that the `Opacity` sits inside the
`Semantics` rather than around it, and that the test holds the *relation*
between the two constants and not only the value.

## Changes

```yaml
frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart:
  DuplicatedParentLine gains `static const opacity = 0.38` with the doc
  comment carrying the decision, and build wraps its Row in
  Opacity(opacity: opacity) inside the Semantics. Geometry, gesture
  arena and label untouched.

frontend/test/notes/note_checkbox_test.dart:
  a new group `what a drawn parent looks like` with three claims — the
  copy's box and words both read at DuplicatedParentLine.opacity and
  below the ticked line under it, which still reads at
  checkedLineOpacity; the live parent above the section reads at 1; and
  the constant is below checkedLineOpacity, asserted as a relation so a
  later retune of either figure cannot silently invert it.
```

## Tests

```yaml
cd frontend && fvm dart format .:   309 files, 0 changed
cd frontend && fvm flutter analyze: No issues found
cd frontend && fvm flutter test:    all green (baseline was green too)
```

The new claims were shown to fail on today's code: with the constant in
place and only the `Opacity` removed, `it is fainter than the ticked line
it heads` fails on `Actual: <1.0>` for the copy's box.

Done-gate greps, all at their stated values: the constant appears once,
`Opacity(` appears once in `drawn_rows.dart`, the test names the constant,
only the two planned files changed, no `drawnParentOpacity` exists, and
`checkedLineOpacity = 0.65` is untouched.

**Not done: the by-hand look.** The plan's last line asks for a nested,
ticked list seen in both brightnesses on a plain note and on a Fog note.
That needs a running device and was not performed here. The widget test
holds the ordering; what it cannot answer is whether 0.38 on a dark Fog
note still reads as faint rather than as missing — which is the risk the
plan itself names.

## Documentation

```yaml
updated:  the doc comment on DuplicatedParentLine.opacity — the value,
          why it is not checkedLineOpacity, why there is no contrast
          floor, what a dark coloured note does to it, and why it is not
          in AppTheme.
untouched (deliberately, per the plan's Boundaries):
  - app_theme.dart — no drawnParentOpacity joins checkedLineOpacity
  - frontend/doc/architecture/editor-screen.md — no paragraph, no trap
  - frontend/CLAUDE.md — the 4.5:1 rule gains no exemption clause
  - note_editor_style.dart, reordering_line.dart — the other two dim
    sites are as they were
  - control_chrome_contrast_test.dart — no pair; the row has no floor
```

## Follow-up

```yaml
- the by-hand check above, on a device in both brightnesses
- a ticked row on a coloured note already sits under 4.5:1 today (3.84 on
  Peach in light, 3.15 on Fog in dark). Named in this task's Boundaries
  as a finding of its own and left alone; it has no task yet.
```
