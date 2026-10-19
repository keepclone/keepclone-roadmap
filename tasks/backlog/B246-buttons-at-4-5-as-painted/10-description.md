# Hold a coloured note's buttons to 4.5:1 as they are painted, not before rounding

# Abstract

On a note with an imported colour, the fill behind the editor's buttons
is checked for 4.5:1 against the note's text colour before it is
rounded to the 8-bit colour the screen paints. Once rounded, it reads
just under 4.5:1 for 88 of the 1012 imported colours tested in light
(lowest 4.482:1) and 13 in dark (lowest 4.488:1). Nobody sees the
difference, but ADR-0033 promises 4.5:1 on that fill and says what the
search returns reads by construction, and a contrast tool on a
screenshot would flag the buttons.

Example: a note imported with the dark teal `#0D2026` is shown in
light. The rule moves it to `#3D95B1`, and the pill behind each editor
button is `#3B8CA6` once rounded. The button's icon, in the note's text
colour `#1F1B13`, measures 4.482:1 on that pill. Before rounding the
same pill measures at least 4.5:1, which is what the rule checked.

How the person would notice: they would not, by eye. 4.482:1 and
4.5:1 look the same. A contrast checker run on a screenshot of the
editor, against the 4.5:1 the app holds every note to, would report
the buttons on these colours as under it.

# Context

Found executing `T122` on 2026-10-19 (its `40-log.md`, the execution
entry's notes, and the lead's entry after it). `T122` did not fix it:
fixing it changes what is painted, and `T122` paints nothing new.

```yaml
the rule, at 3a863672:
  mobile/lib/notes/colour/note_palette.dart
    137-141  controlSurfaceOf: Color.alphaBlend of onSurface at 0.07
             over the note's fill; Flutter returns unrounded channels
    178-190  _readable: the note's fill is rebuilt from HSL, and
             HSLColor.toColor rounds it to 8 bits
    220-223  _reads: measures onSurface against controlSurfaceOf of
             that 8-bit fill, so against the unrounded control
    192-200  _whereItReads' doc says "each step checks the colour as it
             will be painted, after rounding, so the answer reads by
             construction": true for the note's fill, not the control
the record:
  ADR-0033 r4 and "A control is the bound": onSurface clears 4.5:1 on
    the control
  ADR-0033 "It always ends": "The search checks the colour as it will
    be painted, eight bits a channel, so what it returns reads by
    construction"
  ADR-0033 r10 and Cost accepted: the one allowed exception under
    4.5:1 is a ticked checklist row; the control is not one
after T122 (branch refactor/T122-note-colours-from-the-core, in review):
  the rule moves to core/crates/keepclone-core/src/colour.rs; it still
    measures the unrounded control and hands the shell the rounded one
  its test an_icon_on_a_control_over_any_imported_colour_clears_4_5_
    unrounded claims the unrounded control only
  NoteColour's doc (application/messages.rs:1508-1509) says rounding
    can leave the control as low as 4.48:1
```

```yaml
counts (recomputed for this task from T122's vectors,
  core/crates/keepclone-core/vectors/note_colours.json, against
  fixtures/theme.json's onSurface: light #1F1B13, dark #EBE1D4):
  imported colours tested: 1012 (every hue 5 degrees apart, full and
    half saturated, seven lightnesses, plus four named)
  light: 88 under 4.5:1, lowest 4.482:1 (#0D2026 -> fill #3D95B1,
         control #3B8CA6)
  dark:  13 under 4.5:1, lowest 4.488:1 (#88CC00 -> fill #446600,
         control #506F0F)
  Keep's eleven: all clear, lowest 7.26:1 in light, 4.53:1 in dark
```

This was so before `T122`: Flutter rounds the flat fill to 8 bits when
it paints, so the screen held the same rounded control. `T122` makes
the 8-bit control the value the core hands over and writes the limit
on `NoteColour`'s doc.

Keep has no such case: it offers only its eleven colours, and those
clear 4.5:1 here too. The miss is only on colours from outside the
palette, which an importer writes.

# Open questions

- **Which fix.** It changes what is painted, so it is the maintainer's
  choice, made from rendered frames of both on the worst colours in
  light and dark (`#0D2026` light, `#88CC00` dark among them), beside
  today's. No choice is made here.

  | | Fix | What changes on screen | For | Against |
  |---|---|---|---|---|
  | A | Round the control step up: round each channel of the control away from the ink, so the 8-bit control clears 4.5:1 | The control only, by at most 1 level of 255 per channel, on the colours where nearest-rounding fell short; the note's own colour does not move | The note's fill stays exactly as today; the rule's unrounded check still holds, and rounding away from the ink can only raise the contrast | Two roundings in one rule: the fill to the nearest level, the control away from the ink; the control's step over the note shrinks by up to a level on those colours |
  | B | Run the readable search on 8-bit values: measure the control after it is rounded | The note's own colour moves a little, and its control with it: further from the ink on the 101 that missed, and possibly a little closer to the ink on others, where rounding raised the contrast | One rounding everywhere; what is measured is what is painted, which is what ADR-0033's sentence already says | The note's fill moves, and how far and on how many colours is not measured yet |

- Whether `ADR-0033` gains a line in its body for the chosen fix, or
  only has its "reads by construction" sentence made true. The
  preparer reads `doc/adr/00-RULES.md` for which edit this is.

# Goal

On every imported colour, in light and dark, the note's text colour
clears 4.5:1 on the 8-bit control the screen paints, by the fix the
maintainer chose. Keep's eleven and Default paint exactly as today.
ADR-0033 and the code comments say what is true.

# Acceptance Criteria

- A core test holds the 8-bit control, not the unrounded one, at 4.5:1
  or above against `onSurface` for every imported colour in the grid,
  light and dark. It was seen to fail before the fix.
- Keep's eleven and Default hand over the same fill and control as
  before, held by the vectors.
- The colours the fix changes are listed by the vectors' diff: with
  fix A only controls move; with fix B each moved fill is named, and
  none of Keep's eleven is among them.
- The frames the maintainer chose from are recorded in the task.
- `NoteColour`'s doc, `colour.rs` and `ADR-0033` no longer say the
  control can fall under 4.5:1, nor claim more than the code does.

# Evidence

- `T122`'s `40-log.md`, 2026-10-19: the execution entry's note "The
  rounded control is not always above 4.5:1", and the lead's entry
  saying it is filed apart.
- The counts above, recomputed for this task from `T122`'s vectors and
  theme fixture; they match the log.
- `mobile/lib/notes/colour/note_palette.dart` at 3a863672, lines
  137-141 and 220-223: the search measures the unrounded blend.

**Proposed home:** no milestone. After `T122` lands, beside `B242` and
`B243`, the other colour tasks with no milestone; it needs the
maintainer's choice from frames first.
