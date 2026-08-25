# Match the note's spacing, its handle and its caret to Keep's

# Abstract

Every number the editor lays a note out with was inherited rather than
chosen: the two line pitches, the space around the title, the gutter a
boxed line stands in, and the caret's colour, width and height. Keep's
own figures have now been measured, and this task writes them down.

# Context

`B015` established that the note's vertical pitch is something this project
states rather than inherits, and fixed the equality between a wrapped line
and a typed one. It did not choose the pitch itself, and nothing around the
body was given the same treatment.

The reference screenshots are Google Keep on a Galaxy S23 — 1080x2340,
density 3.0, so **3 px is exactly 1 dp**, and Keep's body text measures
16sp, the size this app already draws it at. Every figure below is read off
those shots at that scale.

```yaml
# what Keep does, against what this app does today
body line box:
  keep: 20        # 16sp x 1.25; wrapped and typed lines alike
  ours: 24        # Material's bodyLarge height, 1.5

title:
  size:      24sp in both
  line box:  keep 30.3 (x 1.25) | ours 32 (M3 headlineSmall, 1.33)
  above it:  keep ~45 under the app bar | ours 8
  below it:  keep ~24 to the body's line box | ours 8

gutter, from the screen edge, while the note shows its checkboxes:
  keep:
    handle icon box:   18 -> 42     # 24dp drag_indicator, ink 10 x 15.7
    gap:               16
    checkbox icon box: 58 -> 82     # 24dp box, ink an 18dp square
    gap:               12
    text origin:       ~94
    row:               48           # a single-line item; its text centred
  ours:
    note inset:        16
    handle column:     24 (glyph 20)
    gap:               0            # the gutter's Row puts them flush
    checkbox column:   26 (glyph 20, ink 15)
    gap:               4
    text origin:       70
    row:               one line box

caret:
  keep: 1dp wide, one line box tall, and neutral -- #686868 against #000
        text in light, #E9EAEE against #FCFCFE text in dark
  ours: 2dp wide (AppFlowy's packaged default), one line box tall, and
        colorScheme.primary -- amber, in a note of black text
```

Two readings that were assumed and are wrong: the app is **tighter** than
Keep in the gutter (70 against 94) and under the title (8 against 24), not
looser. Where it is looser is the two line pitches and the caret.

**Keep's box has air because its row is 48dp, not because its box is
small.** An 18dp square sits in a 20dp text line box there too; what keeps
a checklist from reading as a stack of touching boxes is the row minimum. So
the row minimum comes with the glyph size or neither does, and the row is
where `note_checkbox.dart`'s "it never changes the line's height" is
restated as a figure this project chose.

**The checkbox numbers are shared with the card.** `note_text_styles.dart`
exists because a card renders what the editor renders at its own size, and
`noteScaledToBody` answers every figure there for the card's `bodyMedium` —
Keep's own list renders a checklist preview smaller in exactly that way.
Changing the column, the gap or the row therefore changes the notes list as
well, which is correct and wanted.

# Goal

**Every number the editor lays a note out with is stated, and stated
against Keep.**

Each figure is written down where the reader will look for it — the shared
ones in `note_text_styles.dart`, the body's pitch and the caret's width in
`note_editor_style.dart`, its colour beside the other note roles in
`AppTheme`, the title's own spacing in `_Header`, the handle's in
`note_drag_handle.dart` — with the measurement it came from
beside it, the way `NotePalette._barStep` and `AppTheme.checkedLineOpacity`
carry theirs. No number in this list is left as the default of whatever
drew it.

The caret is a neutral bar read off the note's text rather than the app's
accent, in both text stacks, so the title and the body show the user one
caret and not two.

The equality `B015` established is untouched: two lines a return separated
still stand exactly as far apart as two lines that wrapped.

# Acceptance Criteria

```yaml
- given: a note with a one-line title and a body
  when:  the editor is open
  then:  the title stands at the stated distance below the app bar and the
         stated distance above the body, and neither comes from a 48dp
         interactive floor

- given: a title long enough to wrap
  when:  it is drawn
  then:  its lines sit at the stated pitch, and its hint still reads Title
         while it is empty

- given: two body lines a return apart, and two that wrapped
  when:  both are drawn
  then:  they stand exactly as far apart as each other, at the stated pitch

- given: a note showing its checkboxes
  when:  a line is drawn
  then:  the handle, the box and the words stand at the stated columns; the
         line stands at the stated row minimum; and a nested line's box
         still lands where its parent's words begin

- given: a line that wraps past that row minimum
  when:  it is drawn
  then:  it grows with its text, and its box stays beside its first line

- given: the same note on the notes list
  when:  its card is drawn
  then:  the card's checklist reads at the same proportions, through
         noteScaledToBody

- given: the caret in the title, and then in the body
  when:  each is drawn
  then:  both are the same neutral colour at the same width, and read as
         one caret

- given: a note with a colour, in either brightness
  when:  the caret is drawn on it
  then:  it is legible against that colour
```

- Every figure changed carries a comment saying what it was measured
  against, and `frontend/doc/architecture/editor-screen.md` names the one
  place each lives.
- `fvm flutter analyze` clean and `fvm flutter test` green.
- Compared by hand against the reference screenshots, in both brightnesses.

# Evidence

- User report against the shipped app, 2026-08-25, with Keep screenshots of
  a checklist's gutter, a wrapped title, a caret in light, and a full
  Galaxy S23 frame of a dark checklist. Measured 2026-08-26; the figures in
  Context are that measurement
- `flutter/lib/src/material/input_decorator.dart:1108` — the container's
  minimum is `kMinInteractiveDimension` unless the decoration is dense,
  collapsed or expanding, and `InputDecoration.collapsed` keeps `hintText`
  while zeroing `contentPadding` (Flutter 3.32.0)
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_Header`'s `TextField` and its two-property `InputDecoration`
- `frontend/lib/notes/presentation/note_text_styles.dart` —
  `noteCheckboxColumn`, `noteCheckboxGap`, `noteCheckboxGlyph` and
  `noteScaledToBody`
- `frontend/lib/notes/presentation/note_editor/widgets/note_line_gutter.dart`
  — the `Row` that puts the handle and the box flush, and `indentStep`
- `frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart`
  — `width` 24 and the 20dp glyph
- `frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart` —
  `DuplicatedParentLine`, which rebuilds the gutter's geometry by hand
- `frontend/lib/notes/presentation/preview/note_preview_plan.dart:107` —
  the three checkbox figures reaching a card through `noteScaledToBody`
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` —
  `cursorColor: theme.colorScheme.primary`, and `noteBodyLineHeight`, which
  reads the pitch off the theme
- `appflowy_editor-4.0.0/.../style/editor_style.dart:20` —
  `EditorStyle.cursorWidth` defaults to 2.0, and `desktop()` takes it
