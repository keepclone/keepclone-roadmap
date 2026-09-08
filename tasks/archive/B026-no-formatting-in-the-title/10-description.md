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

**The editor's own focus cannot answer the question**, which is what
decides the shape of the fix. `AppFlowyEditor` renders the header *inside*
its `KeyboardServiceWidget`, so the title's field is a descendant of the
editor's focus node — and `hasFocus` covers descendants. When the title
takes the caret, the editor's node still reports focus, its
`_onFocusChanged` sees nothing to do, and the selection it holds is never
cleared. That is the defect's mechanism, and it also rules out watching the
editor's focus instead of the title's. The screen has to own a `FocusNode`
for the title.

**One caret, not two** (maintainer, 2026-09-08). From the user's side a note
has a single caret; a hidden second one sitting in the body while the title
is being typed into is the thing that made this a defect rather than only
the button that acted on it. So the title taking focus takes the note's
caret with it, and the formatting button is live exactly while that one
caret is in the body — which also answers a note just opened for reading,
where there is no caret anywhere and the button is greyed until the body is
tapped.

`B030` carries the neighbouring question this raised — that a note refusing
edits should refuse the caret too — and reverses `B016` to do it. It is not
this task: nothing here changes what a read-only note does.

# Goal

**Formatting is a body control, and the editor says so wherever the caret
is.**

The formatting button is enabled exactly while the note's caret is in the
body. Moving the caret to the title takes it out of the body, disables the
button — greyed and visible, the same unpressable control it already is on a
note this device may not write — and closes the markup strip if it was open.
Moving the caret back into the body enables the button again; it does not
reopen the strip, because the user closed nothing and asked for nothing.

Nothing else changes about the strip: what it formats, how it scrolls, what
it looks like on a note that refuses edits, and the fact that it takes the
bar's place rather than opening over it.

# Acceptance Criteria

```yaml
- given: the caret is in the body and the markup strip is open
  when:  the title is tapped
  then:  the strip closes, the bar comes back, the body's caret is gone,
         and the formatting button is greyed and unpressable

- given: the caret is in the title
  when:  the formatting button is tapped
  then:  nothing opens and nothing in the body changes

- given: the caret is in the title and the button is greyed
  when:  the body is tapped
  then:  the button is pressable again and the strip is still closed

- given: an existing note just opened, with the caret nowhere
  when:  nothing has been tapped
  then:  the button is greyed, and a tap in the body enables it

- given: a note created for this screen, whose body is autofocused
  when:  it opens
  then:  the button is pressable without anything being tapped

- given: the caret is in the body
  when:  the markup strip is used
  then:  it behaves exactly as it does today

- given: a note in the trash
  when:  a greyed control is tapped
  then:  it answers with the same notice it gives today

- given: a note sync has frozen
  when:  a greyed control is tapped
  then:  it stays silent, as it does today
```

- A widget test moves the caret from the body to the title with the strip
  open and fails on today's code: the strip stays, the body keeps its
  selection, and a press on a style button still writes an attribute into
  the body.
- `frontend/doc/architecture/editor-screen.md` says which field the
  formatting row belongs to, what the button does when the caret is
  elsewhere, and why the editor's own focus node cannot be asked.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-08-25, with a Keep screenshot
  showing the underlined **A** greyed in place while the caret is in the
  title
- Maintainer, 2026-09-08: a note has one caret, and the note "feels like a
  text file"
- `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart`
  — the doc comment stating that the selection outlives the tap and is not
  derived from focus
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart`
  — `_MarkupButton`, disabled rather than hidden, and the reasoning for it
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_formatting`, the two callbacks that flip it, and a `_Header` whose
  `TextField` carries no `FocusNode`
- `appflowy_editor-6.2.0/.../service/editor.dart:314-334` — the header is
  built inside `KeyboardServiceWidget`, so the editor's focus node covers
  the title
- `appflowy_editor-6.2.0/.../keyboard_service_widget.dart:302-324` — the
  focus listener that would have cleared the selection, and why it never
  runs
