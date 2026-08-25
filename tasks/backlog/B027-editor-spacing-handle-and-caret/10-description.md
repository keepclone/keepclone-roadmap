# Match the note's spacing, its handle and its caret to Keep's

# Abstract

Six numbers in the editor were never chosen: the gap under the title, the
title's own line spacing, the checkbox column and its gap, the drag
handle's size, and the caret's colour and height.

# Context

`B015` established that the note's vertical pitch is something this project
states rather than inherits, and fixed the body's. The numbers around the
body were never given the same treatment, and the shipped app reads visibly
looser than Keep in every one of them. Each is listed here with what sets
it today.

```yaml
title to body:
  today: InputDecorator's default contentPadding for an unfilled borderless
    M3 field - EdgeInsetsDirectional.fromSTEB(0, 8, 0, 8) - plus a content
    box floored at kMinInteractiveDimension, 48dp, because the field is not
    dense. A one-line title therefore occupies at least 64dp
  set in: nothing. _Header's InputDecoration states only hintText and
    border

title line to title line:
  today: whatever height textTheme.headlineSmall carries
  set in: nothing. _Header passes the style through and states no height

checkbox column and its gap:
  today: noteCheckboxColumn 26, noteCheckboxGap 4, noteCheckboxGlyph 20
  set in: note_text_styles.dart, and read by NoteCheckbox and by
    NoteLineGutter.indentStep, which is the sum of the first two

drag handle:
  today: NoteDragHandle.width 24 around a 20dp glyph
  set in: note_drag_handle.dart

handle to box:
  today: nothing at all - the gutter's Row puts them flush, and the only
    separation is the slack inside each one's own box
  set in: note_line_gutter.dart

caret:
  today: colorScheme.primary, which is amber in this app's seeded scheme,
    at the packaged 2.0 width in both text stacks; the body's caret is as
    tall as the line box, which B015 made a full line high including its
    leading, so it stands above and below the text it sits in
  set in: noteEditorStyle's cursorColor for the body; nothing for the
    title, which takes the same colour from the theme
```

Three of the six are framework defaults and one is an accident of layout.
The caret is the odd one: its colour is stated, and stated wrongly — an
amber bar in a note of black text is the app's accent doing a job that
belongs to the text. Keep's is a thin neutral bar about as tall as the
letters beside it.

The checkbox numbers are shared. `note_text_styles.dart` exists because a
card renders what the editor renders at its own size, and `noteScaledToBody`
answers every figure there for the card's `bodyMedium`. Changing the column
or the gap therefore changes the notes list as well — which is correct and
wanted, and is the reason those two numbers live where they do rather than
in the widget.

# Open Questions

```yaml
the_numbers_themselves:
  question: what each of the six should be
  why_open: the reference screenshots are crops at an unknown scale, so
    Keep's figures have to be recovered from a known landmark - the 16dp
    body inset is the one visible in every shot - before any target can be
    written down. Doing that measurement is the first half of preparing
    this task
title_field_or_not:
  question: whether the title stays a TextField with a stated contentPadding
    or gives up InputDecoration entirely
  why_open: the decoration supplies the hint, which is wanted; it also
    supplies a 48dp floor, which is not. Whether the floor can be dropped
    without losing the hint is an implementation question nobody has tried
caret_height:
  question: whether the body's caret is given an explicit height or left as
    the line box
  why_open: AppFlowy takes a cursorHeight and centres the caret in the line
    when it is given one, so this is reachable - but B015's whole point was
    that the line box is one line high, and shortening the caret inside it
    is a second statement about the same box
the_card:
  question: whether the notes list is checked in the same pass
  why_open: the checkbox figures reach it through noteScaledToBody, so it
    moves whether or not anyone looks at it
```

# Goal

**Every number the editor lays a note out with is stated, and stated
against Keep.**

Each of the six above is written down where the reader will look for it —
the shared figures in `note_text_styles.dart`, the caret in
`noteEditorStyle`, the title's own spacing in `_Header` — with the
measurement it came from beside it, the way `NotePalette._barStep` and
`AppTheme.checkedLineOpacity` carry theirs. No number in this list is left
as the default of whatever drew it.

The caret is a neutral bar read off the note's text rather than the app's
accent, in both text stacks, so the title and the body show the user one
caret and not two.

The body's own pitch, which `B015` fixed, is unchanged.

# Acceptance Criteria

```yaml
- given: a note with a one-line title and a body
  when:  the editor is open
  then:  the gap between them is the stated figure, and does not come from
         a 48dp interactive floor

- given: a title long enough to wrap
  when:  it is drawn
  then:  its lines sit at the stated pitch

- given: a note showing its checkboxes
  when:  a line is drawn
  then:  the handle, the box and the words stand at the stated columns, and
         a nested line's box still lands where its parent's words begin

- given: the same note on the notes list
  when:  its card is drawn
  then:  the card's checklist reads at the same proportions, through
         noteScaledToBody

- given: the caret in the title, and then in the body
  when:  each is drawn
  then:  both are the same neutral colour and read as one caret

- given: a note with a colour, in either brightness
  when:  the caret is drawn on it
  then:  it is legible against that colour
```

- Every figure changed carries a comment saying what it was measured
  against, and `frontend/doc/architecture/editor-screen.md` names the one
  place each lives.
- The existing pitch tests from `B015` still pass unchanged: two lines a
  return separated stand exactly as far apart as two lines that wrapped.
- `fvm flutter analyze` clean and `fvm flutter test` green.
- Compared by hand against the reference screenshots, in both brightnesses.

# Evidence

- User report against the shipped app, 2026-08-25, with Keep screenshots of
  a checklist's gutter, a wrapped title, an empty note and a caret in both
  brightnesses
- `flutter/lib/src/material/input_decorator.dart` — the unfilled borderless
  M3 default `fromSTEB(0, 8, 0, 8)`, and the `kMinInteractiveDimension`
  floor on a non-dense field (Flutter 3.32.0)
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_Header`'s `TextField` and its two-property `InputDecoration`
- `frontend/lib/notes/presentation/note_text_styles.dart` —
  `noteCheckboxColumn`, `noteCheckboxGap`, `noteCheckboxGlyph` and
  `noteScaledToBody`
- `frontend/lib/notes/presentation/note_editor/widgets/note_line_gutter.dart`
  — the `Row` that puts the handle and the box flush, and `indentStep`
- `frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart`
  — `width` 24 and the 20dp glyph
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` —
  `cursorColor: theme.colorScheme.primary`, and the reasoning `B015` left
  about the line box the caret is measured from
- `appflowy_editor-4.0.0` — `EditorStyle.cursorWidth` defaults to 2.0, and
  `AppFlowyRichText` centres the caret in the line when a `cursorHeight` is
  given
