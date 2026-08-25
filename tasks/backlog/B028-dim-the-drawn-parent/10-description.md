# Dim the parent drawn above a checked child

# Abstract

The copy of a parent drawn above a ticked child is at full strength, so it
is the brightest thing in a section of dimmed lines.

# Context

`F010` sinks a ticked line into the checked section, and a ticked line
nested under an unticked parent would land there under nothing — so
`DuplicatedParentLine` draws a copy of the parent above it. The copy is not
part of the document: it carries no handle, answers no tap, and the line it
copies is still up in the unticked list where it can be ticked.

Everything else in that section is dimmed. `note_editor_style.dart` wraps a
ticked row in `Opacity(AppTheme.checkedLineOpacity)`, and
`AppTheme.checkedLineOpacity`'s doc comment says why the dim is over the
whole row rather than the text: "what is done is the item and not the
sentence". `ReorderingLine` applies the same value to a lifted ticked row.

The copy takes neither. It builds its text from `theme.textTheme.bodyLarge`
and its box from `AppTheme.noteCheckbox`, both at full strength, so a
section of half-lit ticked lines is headed by a bright unticked one — which
reads as the live, actionable line of the group. It is the opposite of what
it is: the least actionable row on the screen, drawn as the most.

Keep's own rendering has it dimmer than the ticked lines around it, not
equal to them. In the reference screenshot the live `Parent` is full
strength, the struck `Child` under it is dimmed, and the copy between them
is fainter than either.

# Open Questions

```yaml
how_far:
  question: whether the copy takes checkedLineOpacity or a value of its own
  why_open: the reference has it below the ticked rows, not level with
    them, and this project has one dim constant. A second one needs its own
    reason written down beside it
contrast:
  question: whether a row that is a reference rather than content still has
    to clear 4.5:1
  why_open: checkedLineOpacity is 0.65 precisely because a ticked item is
    still read back; a duplicate of a line that is on screen a second time
    is not, and the same argument does not carry over unchanged
```

# Goal

**A drawn parent reads as what it is: a reference, not a line to act on.**

The copy is dimmed as a whole row — its words and its box together, the way
a ticked row is dimmed — so a section of ticked lines has nothing brighter
than its own contents standing in it. The value is written down with the
measurement or the reasoning behind it, beside the one it is a step from.

Nothing else about the copy changes: it stays out of the document, out of
the gesture arena, and out of semantics as anything but "Parent of the item
below".

# Acceptance Criteria

```yaml
- given: a checklist with an unticked parent and a ticked child under it
  when:  the checked section is drawn
  then:  the copy of the parent is dimmer than the ticked lines below it,
         and its box is dimmed with its words

- given: the same note
  when:  the live parent above the section is drawn
  then:  it is at full strength, and unmistakably the brighter of the two

- given: the same note
  when:  the copy is tapped
  then:  nothing happens, as today
```

- A widget test reads the opacity over the copy and fails on today's code,
  the way `note_checkbox_test.dart` already holds `checkedLineOpacity` over
  a ticked row.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-08-25, with a Keep screenshot
  in dark mode showing the live parent, the faint copy and the struck child
  at three visibly different strengths
- `frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart` —
  `DuplicatedParentLine`, its `bodyLarge` text and its
  `AppTheme.noteCheckbox` box, with no dim over either
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart:448`
  — the `Opacity` a ticked row is wrapped in
- `frontend/lib/core/theme/app_theme.dart` — `checkedLineOpacity`, the 0.65
  and the reasoning that fixed it
- `frontend/test/notes/note_checkbox_test.dart` — the existing assertion on
  a ticked row's opacity
