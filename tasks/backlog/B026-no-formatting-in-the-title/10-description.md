# Keep formatting out of the title

# Abstract

The markup strip stays open when the caret moves to the title, and its
buttons then format the body the user is not looking at.

# Context

A note's title is a plain `TextField` in `_Header`. The body is an
`AppFlowyEditor`. They are two different text stacks, and the markup strip
`F004` built belongs entirely to the second one: `MarkupToolbar`'s doc
comment says so — "the buttons act on whatever the editor's selection is at
the moment of the press. That selection outlives the tap — AppFlowy keeps it
on the `EditorState` rather than deriving it from Flutter's focus".

That is exactly right for the case it was written for, and it is what makes
this a defect. Tap into the body, open the strip, then tap into the title:
the strip is still there, the title has the caret, and pressing **B** bolds
whatever the body last had selected — off screen, silently, and undoable
only from the strip that is about to be replaced by the bar again. Nothing
in the title is formattable at all: a note's title is one plain string on
the record, and neither Keep nor this app has ever offered markup in it.

Keep answers this by disabling the control. The screenshots show the
underlined **A** greyed out, still in its place in the row, on a note whose
caret is in the title and whose body is empty. The button never leaves the
row — the row would jump sideways if it did, and `_MarkupButton`'s own doc
comment already argues that case for the read-only note: "disabled rather
than hidden ... a greyed control is how the bar says 'here, but not on this
one'".

The screen has no idea which field has focus. `_Header`'s `TextField` is
built with no `FocusNode`, so it makes its own and nobody can read it, and
`_formatting` is a plain `bool` on the state that only the two buttons
touch.

# Goal

**Formatting is a body control, and the editor says so wherever the caret
is.**

While the caret is in the title, the formatting button is disabled and
visible — the same greyed, unpressable control it already is on a note this
device may not write — and the markup strip, if it is open, closes the
moment focus reaches the title. Moving the caret back into the body enables
the button again; it does not reopen the strip, because the user closed
nothing and asked for nothing.

Nothing else changes about the strip: what it formats, how it scrolls, what
it looks like on a note that refuses edits, and the fact that it takes the
bar's place rather than opening over it.

# Open Questions

```yaml
where_focus_is_read:
  question: whether the screen owns a FocusNode for the title or watches
    the editor's own focus instead
  why_open: the two are not complements - the body can lose focus without
    the title gaining it, and a note opened with autoFocus starts in the
    body. Which of the two is the source decides what happens on the third
    state, where neither has focus
neither_has_focus:
  question: what the button does when nothing is focused at all
  why_open: the editor keeps its selection when focus goes, so formatting
    would still act on something; disabling on "not the body" and disabling
    on "the title" differ only here
```

# Acceptance Criteria

```yaml
- given: the caret is in the body and the markup strip is open
  when:  the title is tapped
  then:  the strip closes, the bar comes back, and the formatting button is
         greyed and unpressable

- given: the caret is in the title
  when:  the formatting button is tapped
  then:  nothing opens and nothing in the body changes

- given: the caret is in the title and the button is greyed
  when:  the body is tapped
  then:  the button is pressable again and the strip is still closed

- given: the caret is in the body
  when:  the markup strip is used
  then:  it behaves exactly as it does today

- given: a note in the trash, or one sync has frozen
  when:  the caret is anywhere
  then:  the button is greyed and says why, as it does today
```

- A widget test moves focus from body to title with the strip open and
  fails on today's code: the strip stays, and a press on a style button
  still writes an attribute into the body.
- `frontend/doc/architecture/editor-screen.md` says which field the
  formatting row belongs to and what the button does when the caret is
  elsewhere.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-08-25, with a Keep screenshot
  showing the underlined **A** greyed in place while the caret is in the
  title
- `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart`
  — the doc comment stating that the selection outlives the tap and is not
  derived from focus
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart`
  — `_MarkupButton`, disabled rather than hidden, and the reasoning for it
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_formatting`, the two callbacks that flip it, and a `_Header` whose
  `TextField` carries no `FocusNode`
