# Result

## Commit

```
feat(editor): give the title the controls that act on it

The checkbox menu stood on the app bar beside pin and archive, where it
was the one control about the note's content rather than about the note
as a record. Keep draws it at the title's own top-right corner, and the
bar is left carrying one kind of thing.

The title had no way to be emptied either: clearing a wrapped three-line
title was a select-all or a held backspace. It now carries a clear
button on its last line, on screen while it has the caret and something
in it, and stepping one control in whenever the menu is beside it.

Both are drawn over the field rather than laid out beside it, so the
title keeps no permanent right inset, and each is anchored to an edge
the field reports -- the top for the menu, the bottom for the clear
button -- because a title that wraps to any number of lines has no
height either of them could be placed from.

Closes F066
```

## Summary

The checkbox menu moved off the app bar and onto the note, at the title's
top-right corner, as a bare `more_vert` with no fill; the app bar is left
with pin and archive. The title gained a clear button at the end of its
last line, wearing the note-coloured pill every other action wears, on
screen only while the title has the caret and text in it.

Where to look: `_Title` in `note_editor_screen.dart` is the whole layout
decision — a `Stack` whose only unpositioned child is the field, with the
overhang of each control's touch target carried as padding inside it. The
two facts that are not obvious from the diff are written down as traps in
`editor-screen.md`: a controller written to in code never reaches
`onChanged`, and a child hanging past a `Stack` is unhittable however the
clip behaviour is set.

## Changes

```yaml
frontend/lib/core/theme/app_theme.dart:
  - AppTheme.bareGlyphs: the chrome for a control that paints no fill —
    the note's own text colour, stepping down one role when it refuses.
    A fifth builder beside the four, and not a global iconButtonTheme,
    for the reason that class already states

frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart:
  - Icons.more_vert, no fill and no noteColour: the chrome comes from
    AppTheme.bareGlyphs through PopupMenuButton.style, which Flutter
    hands straight to the IconButton it builds
  - both doc comments say the title's corner is where it stands, and why
    the glyph the bottom strip already wears is now the right one
  - the document-root listener, the three entries, readOnly,
    SayWhyDisabled, the tooltip and the semantic label are untouched

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - the app bar's actions are pin and archive
  - _Header keeps the attention and copy strips and passes the title's
    new dependencies through: the editor state, the note's colour and
    the trash's notice
  - new _Title: B027's three figures, the field verbatim, and the stack
    that draws both controls over it — the menu on the first line box,
    the clear button on the last, and the step-in while the mode is on
  - new _ClearTitle: gated on the title's text and on the note's caret
    being in it -- `hasFocus && editorState.selection == null`, because
    the node goes on reporting focus after the body takes the caret --
    wearing the rounded pill, reporting the edit itself because a
    controller write does not, and riding in a TextFieldTapRegion so
    pressing it is not a tap outside the field it is drawn on

frontend/doc/architecture/editor-screen.md:
  - new section: what is drawn over the title, both anchors, the
    step-in, the focus gate, and why the two wear different chrome
  - three traps bound to the editor screen: the controller write that
    skips onChanged, the Stack child no tap reaches, and the title's
    focus node outliving the caret it took
  - the app bar's section and the checkbox section no longer say the
    menu is on the bar; the title's spacing section names _Title
```

## Tests

```yaml
fvm flutter analyze: no issues
fvm flutter test: all green
fvm dart format --set-exit-if-changed .: nothing to fix
baseline before the first edit: analyze clean, 1857 tests green

new, in note_editor_screen_test.dart:
  - the menu stands at the title and not in the AppBar, centred on the
    first line box, its fill ending on the note's ruler
  - and it is a bare glyph: transparent chrome, more_vert, drawn in
    onSurface
  - the app bar keeps two actions on a note showing its checkboxes
  - the clear button's focus gate, and its text gate
  - and that it goes when the body takes the caret, driven by setting
    the editor's selection -- which is what a tap in the body does on a
    device, and what a tap in a widget test does not
  - clearing empties the field, puts the empty title on the record and
    leaves the caret in the title
  - and the same with a mouse, which is what holds the tap region: the
    test fails on the focus check without it
  - a three-line title takes the menu on its first line box and the
    clear button on its last, with no overlap
  - a one-line title steps the clear button in beside the menu and back
    out again when the mode is switched off
  - the clear button wears the note's own colour, rounded
  - in the trash both refuse and say why

new, in control_chrome_contrast_test.dart:
  - the bare glyph's pair, enabled and disabled, on the uncoloured note
  - and enabled against every one of the eleven swatches, in both
    brightnesses

by hand on an emulator (Android 16, emulator-5554, against the running
stack on :8080), which is the picture no widget test reads:
  - a one-line title with the caret in it and the boxes on: the menu at
    the corner, the clear button one control in, no overlap, and the two
    standing exactly under the app bar's archive and pin
  - a three-line title: the menu on the first line box, the clear button
    on the last, the wrapped middle line running under neither
  - the caret in the body: the clear button gone, the bare menu left
  - Coral in light and in dark: the pill a visible step off the note,
    the bare glyph at the strength of the note's own words

tool/golden_path_check.py on the same emulator: ALL CHECKS PASSED
  (not this task's gate; run because the change is on the one screen it
  walks, and enrolling the device is what made the pictures possible)
```

## Documentation

Updated in the same pass as the code: `editor-screen.md` — the new
section on the title's controls, its two traps, the app bar's list, the
checkbox mode's account of where the menu appears, and the title's
spacing section. `cairn arch check` is clean.

Deliberately left alone: no ADR. Nothing here is a decision with reach
past this screen — ADR-0007 and ADR-0033 both stand untouched, and the
chrome the menu gave up is B025's, whose reason for a fill does not
apply to a control that carries none.

## Follow-up

- The outermost 4dp of each control's touch target is transparent
  padding that falls outside the stack, and is therefore dead to taps
  (the fill itself is live to its last pixel). Buying it back means
  giving the stack room the note's own inset currently owns.
- **Two carets are visible at once on a checklist note.** The title's
  field keeps Flutter focus after the body takes the caret, so it goes on
  painting its own cursor while a body line carries the note's — which is
  what `B026` says must never happen. It predates this task and shows up
  here because the two controls made it visible; fixing it means the
  screen's one-caret machinery, not this control.
- `B030` still holds the question of whether a note that refuses edits
  should take a caret at all. While it does, the clear button is drawn
  on a trashed note and refuses; if B030 lands, this control disappears
  there instead and the trash test changes with it.
