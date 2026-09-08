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

The copy takes neither. Its words are drawn in the style the editor lays
every line out in, read off the `EditorState`, and its box in
`AppTheme.noteCheckbox` — both at full strength, so a section of half-lit
ticked lines is headed by a bright unticked one, which reads as the live,
actionable line of the group. It is the opposite of what it is: the least
actionable row on the screen, drawn as the most.

Keep's own rendering has it dimmer than the ticked lines around it, not
equal to them. In the reference screenshot the live `Parent` is full
strength, the struck `Child` under it is dimmed, and the copy between them
is fainter than either.

## Decision

Settled with the maintainer on 2026-09-08. The two questions the task was
filed with — how far, and whether the row owes 4.5:1 — turned out to be one
question, because the arithmetic leaves no room between them: in light,
`onSurface` at 0.65 over the note reads at 5.2:1, at 0.6 it is already
under 4.5:1, and at 0.5 it is at the 3:1 floor. A copy held to either
contrast rule cannot be dimmer than the ticked rows, which is the state the
report is about.

```yaml
value:   0.38, a constant of its own
where:   on DuplicatedParentLine, in drawn_rows.dart — and nowhere else
floor:   none — the row is exempt from the contrast rule
why_exempt: >-
  The copy is the second rendering of words that stand at full strength one
  section up on the same screen, and it answers nothing. What has to be
  read is up there; what stands here says only "the item below belongs to
  that one".
why_0_38: >-
  Material's own strength for a thing that is on screen and cannot be
  acted on, which is exactly what the copy is. It is also what puts the
  copy visibly below a ticked row rather than a shade below it.
exception_to: >-
  frontend/CLAUDE.md's "text contrast of at least 4.5:1 in both
  brightnesses". Intended, for this one row.
why_local: >-
  The copy is drawn by the note editor and by nothing else. A figure that
  one widget uses is that widget's, so the constant and the whole of its
  reasoning — the value, the exemption, what a coloured note does to it —
  sit on the constant itself. AppTheme, the architecture doc and CLAUDE.md
  are deliberately not touched: a small local thing stays small and local.
```

# Goal

**A drawn parent reads as what it is: a reference, not a line to act on.**

The copy is dimmed as a whole row — its words and its box together, the way
a ticked row is dimmed — so a section of ticked lines has nothing brighter
than its own contents standing in it. The value is written down with the
reasoning behind it, the contrast exception included, on the constant in
the file that draws the copy — and nowhere else.

Nothing else about the copy changes: it stays out of the document, out of
the gesture arena, and out of semantics as anything but "Parent of the item
below".

# Acceptance Criteria

```yaml
- given: a checklist with an unticked parent and a ticked child under it
  when:  the checked section is drawn
  then:  the copy of the parent is dimmer than the ticked line below it,
         and its box is dimmed with its words

- given: the same note
  when:  the live parent above the section is drawn
  then:  it is at full strength, and unmistakably the brighter of the two

- given: the same note
  when:  the copy is tapped
  then:  nothing happens, as today
```

- A widget test reads the opacity over the copy's box and over its words,
  fails on today's code, and holds the copy below the ticked row — the way
  `note_checkbox_test.dart` already holds `checkedLineOpacity` over a
  ticked row.
- The constant's doc comment carries the reasoning above. `app_theme.dart`,
  `frontend/doc/architecture/editor-screen.md` and `frontend/CLAUDE.md`
  are unchanged.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-08-25, with a Keep screenshot
  in dark mode showing the live parent, the faint copy and the struck child
  at three visibly different strengths
- `frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart` —
  `DuplicatedParentLine`, its words in the editor's own text style and its
  `AppTheme.noteCheckbox` box, with no dim over either
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` —
  `_rowsAround`, the `Opacity` a ticked row is wrapped in and the copy
  standing outside it
- `frontend/lib/core/theme/app_theme.dart` — `checkedLineOpacity`, the 0.65
  and the reasoning that fixed it
- `frontend/test/notes/note_checkbox_test.dart` — `dimOver`, and the
  existing assertion on a ticked row's opacity
- The contrast this app's two schemes give blended text, measured during
  preparation (`onSurface` for the words, `onSurfaceVariant` for the box,
  both over the plain note surface):

  | opacity | light words | light box | dark words | dark box |
  |---|---|---|---|---|
  | 0.65 | 5.22 | 3.50 | 6.57 | 5.20 |
  | 0.60 | 4.44 | 3.11 | 5.76 | 4.60 |
  | 0.50 | 3.27 | 2.49 | 4.36 | 3.57 |
  | 0.38 | 2.35 | 1.94 | 3.03 | 2.58 |

  On a coloured note every row sits lower: a ticked row is already at 3.84
  on Peach in light and 3.15 on Fog in dark today.
