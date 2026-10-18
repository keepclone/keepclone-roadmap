# Make "Open the note" readable on a coloured note

# Abstract

On a kept copy with a colour, the "Open the note" button under the
title is drawn in the app's accent colour on the note's colour. It
reaches 3.93:1 on Fog in dark, 3.09:1 on Peach in light and 1.88:1 on
an imported colour moved to the bound in light, where text owes 4.5:1.
The button is the way from the copy to the note it was made from, and
on these colours it is hard to read.

Example: a Peach note was edited on a phone that was away too long, so
the app kept a copy. In light, the copy's editor says "A copy kept
because this device was away too long to merge its edit." and, beside
it, "Open the note" in the accent colour on Peach, at 3.09:1.

# Context

Found executing `T108` on 2026-10-18 (its `40-log.md`, "Noticed,
reported to the lead", and `50-result.md`, Noticed). `T108` moved the
editor's quiet readers on a coloured note to the note's text colour
(`onSurface`), including the copy's line beside this button. It left
the button alone: it is not a quiet reader, and which ink a text button
takes on a coloured note is a look choice.

```yaml
code, at 89a03e26:
  mobile/lib/notes/editor/widgets/copy_notice_line.dart
    20       openTheNoteLabel = 'Open the note'
    60-63    TextButton with no style: the SDK draws its label in
             colorScheme.primary, whatever the note's colour
slice: mobile/editor (cairn context); it may reach colour/note_palette.dart
binds: ADR-0033 (a note's colour, rendered per brightness)
frames: T108's artifacts-89a03e26/before-moved-blue-light.png and
  after-moved-blue-light.png show the button on #0000FF in light
```

The ratios were measured by `T108`'s executor on the real
`NoteEditorScreen` under `AppTheme`, on coloured notes only; the
button on Default was not measured.

Keep has no kept copies, so it has no such button to compare
(`copy_notice_line.dart`'s doc says the same). This is the only accent
text button the editor draws on the note's fill; the banner and the
dialogs it shows draw on their own surfaces.

## Open questions

- **Which ink "Open the note" takes on a coloured note.** A look choice
  for the maintainer, best made from rendered frames of each option on
  Fog dark, Peach light and an imported colour. Options seen so far,
  none chosen:
  - the note's text colour (`onSurface`), as the editor's other
    buttons (`B198`) and the line beside it (`T108`) do; it reads, but
    no longer stands out as the one thing to press;
  - a pill on the note's control surface (`controlSurfaceOf`) with an
    `onSurface` label, as the editor's button pills do; it reads and
    still looks pressable;
  - an accent shade moved per fill until it clears 4.5:1; it keeps the
    accent hue, and adds a rule ADR-0033 does not have.
- Whether the answer is a rule for every accent text button on a
  coloured note, to be written into ADR-0033, or only for this one.

**Proposed home:** no milestone until the maintainer answers the ink
question. It is a design question about the ink of an accent-coloured
text button on a coloured note; once answered, the change is small and
fits beside the other colour work in the editor.

# Goal

On a kept copy with a colour, in light and dark, "Open the note" clears
4.5:1 against the note's fill, on the eleven and on imported colours.
On Default it looks as it does today. The button keeps its words and
its place.

# Acceptance Criteria

- On a coloured note, light and dark, the button's label draws the ink
  the maintainer chose, and it clears 4.5:1 on the eleven and the
  imported grid, held by a test. Its coloured claims were seen red on
  the code before the change.
- On Default the label draws `colorScheme.primary`, as today, held by
  a test, and its ratio on Default is measured and stated.
- `mobile/doc/architecture/editor.md`, "The note's colour", says what
  the button draws on a coloured note, and why.
- Frames of a kept copy's line on a coloured note, light and dark,
  before and after.

# Evidence

- At `89a03e26`: `copy_notice_line.dart:60-63`, a `TextButton` with no
  style, so its label is the scheme's `primary`.
- `T108`'s `40-log.md`, "Noticed, reported to the lead": 3.93:1 on Fog
  in dark, 3.09:1 on Peach in light, 1.88:1 on an imported colour
  moved to the bound in light.
- `T108`'s `before-moved-blue-light.png`: the label in a dark olive on
  the blue fill.
