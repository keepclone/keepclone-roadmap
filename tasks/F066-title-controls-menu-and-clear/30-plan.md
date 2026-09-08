# Plan

All line numbers are against `main` at `37332e0`, which is where `B025`
landed. A worktree still on an older tip is behind on `app_theme.dart`,
`checklist_menu.dart` and the editor screen's app bar; start from `main`.

# Analysis

```yaml
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  app bar (~317-347): actionsPadding end 12, then actions
    [_PinAndArchive, ChecklistMenu], each already taking noteColour
  _Header call site (~420-432): attention, copyMark, titleController,
    titleFocus, onTitleChanged, onMoveToBody, readOnly. editorState,
    noteColour and the trash's _sayItCannotBeEdited are all in scope
    there and none of them is passed down yet
  _Header (~1001-1133): two optional strips and the title, in a Column.
    The title is a Padding(top 45, bottom 24) around a TextField with
    InputDecoration.collapsed, style headlineSmall at height 1.25, and
    the three figures B027 stated as private constants on _Header

frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart:
  listens to editorState.document.root, renders SizedBox.shrink() while
  the mode is off, wraps a PopupMenuButton in SayWhyDisabled and in an
  IconButtonTheme of AppTheme.roundedActions(colours, noteColour:). The
  glyph is Icons.checklist and the doc comment argues for it, and for
  the app bar as the place Keep puts the menu

frontend/lib/core/theme/app_theme.dart:
  roundedActions/circularActions/formattingToggles/litFormattingToggle
  are builders, deliberately not a global ThemeData.iconButtonTheme, so
  an unwrapped IconButton falls back to M3's own defaults rather than to
  anything this app states. There is no entry for a control with no fill
```

Two facts the code already settles, and neither is negotiable here:

* **`controller.clear()` does not call `onChanged`.** `EditableText` fires
  it from `_formatAndSetValue` (`editable_text.dart:4442`), which the IME
  and the field's own actions reach and a programmatic controller write
  does not — the class documents the same for `inputFormatters`
  (`editable_text.dart:1590`). Clearing therefore has to tell
  `onTitleChanged` itself, or the note keeps the old title on the record
  while showing an empty field.
* **An `InkWell` does not take focus on tap** (`ink_well.dart`,
  `handleTap`), so the title keeps the caret when the button under it is
  pressed. That is what makes a focus-gated control tappable at all.

**ADR-0033 covers the bare glyph rather than being bent by it.** Its rung
is the one a control on a *bar* spends so the bar need not, and the menu at
the title is on the note itself, with no bar under it and no fill of its
own. The pair it then has to clear — `onSurface` against the note — is the
one that ADR's own cost section already holds every swatch to in both
brightnesses. So there is nothing to amend, and the contrast test gains a
case rather than a new rule.

Existing instruments the tests already have: `theTitle()`,
`chromeOf(tester, tooltip)` for a control's `Material`, and
`fillRectOf(tester, tooltip)` for its fill's rect
(`note_editor_screen_test.dart:799-820`). `Icons.checklist` appears
nowhere else in `frontend/lib`; `Icons.more_vert` appears once, on the
bottom strip's overflow, and `editor_bottom_bar_test.dart` finds it by
icon — inside a harness that pumps only the bar, so the second `more_vert`
this task adds does not reach it.

# Implementation Strategy

**The title and its controls become one widget.** `_Header` keeps the
attention and copy strips and hands the rest to a new private `_Title` in
the same file, which takes over B027's three figures. `_Header` gains
`editorState`, `noteColour` and `onDisabledTap` and passes them through;
all three are already in scope at the call site.

**Both controls are positioned from an edge the field reports, not from
its height.** A `Stack` whose only unpositioned child is the `TextField`
takes the field's size, so `top: 0` is the first line's top and
`bottom: 0` the last line's bottom whatever the title wrapped to. Each
control is centred on its line box, which means its 48dp box overhangs
that box by the same amount at each end — so the stack does not clip.

**One `ListenableBuilder` on `editorState.document.root` drives both.**
It is the listener `ChecklistMenu` already uses, and it is what makes the
menu appear in the same frame the boxes do; putting the clear button's
horizontal offset under the same builder is what makes the step-in happen
in that frame too rather than a rebuild later.

**The clear button reads the controller and the focus node, and nothing
else.** Both are already `Listenable` and both are already owned by the
screen, so there is no new state and no `setState` — the condition is a
merged listenable around the button alone, not a rebuild of the header.

Shapes rejected:

```yaml
a suffixIcon on the field:
  why_not: B027 replaced the decoration with InputDecoration.collapsed to
    drop the 48dp floor; a suffix would bring an InputDecoration back and
    with it the figure that task removed
measuring the last line's trailing edge:
  why_not: a TextPainter at the field's width in the field's style is a
    second copy of the field's own layout, remeasured on every keystroke,
    to place a control the field's own bottom edge already locates
a permanent right inset on the field:
  why_not: one always-lost column on every line of every title, to avoid
    an overlap that happens only on a last line running to the edge
CustomMultiChildLayout for the step-in:
  why_not: settled with the maintainer 2026-09-08 - the mode's own state
    decides the offset, so no delegate and no dp threshold is needed
extracting a shared X with F067's note_line_clear.dart:
  why_not: different control, different semantics, deliberately different
    drawing; F067 is in-progress and its X reserves a column
```

# Files to Modify

```yaml
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - the app bar's actions lose ChecklistMenu and keep _PinAndArchive
  - the class doc comment stops saying the app bar carries the menu
  - _Header takes editorState, noteColour and onDisabledTap, and gives
    the title away to _Title
  - new private _Title: the padding, the field, and the stack that puts
    the two controls over it; it owns B027's three figures
  - new private clear button: its listenables, its pill, its semantics,
    and the clear that also reports the edit

frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart:
  - Icons.more_vert, and the doc comment that argued against it replaced
    by the reason the corner changes the argument
  - the class doc comment stops calling the app bar the menu's place
  - noteColour and the IconButtonTheme go: the control wears no fill

frontend/lib/core/theme/app_theme.dart:
  - an entry for a control that fills nothing, so the bare menu's
    enabled and disabled foregrounds are stated where every other
    control's are rather than inline in a widget

frontend/doc/architecture/editor-screen.md:
  - the title's spacing section says _Header states B027's three
    figures; _Title states them now (~73-85)
  - "The app bar keeps pin and archive" loses the menu from that
    sentence (~679)
  - "a ChecklistMenu appears in the app bar" says where it appears now,
    and why the glyph changed (~1130)
  - the title's section gains what is drawn over the field: the two
    anchors, the step-in while the mode is on, and the focus gate
  - the trap that programmatic controller writes skip onChanged, bound
    to the editor screen

frontend/test/notes/note_editor_screen_test.dart:
  - the checkbox-menu tests move off the app bar: presence still follows
    the document's mode, but at the title
  - "the app bar keeps pin and archive, and nothing else" gains the case
    that made it interesting - a note showing its checkboxes
  - new: the clear button's focus gate, its clear-and-report, the caret
    it leaves behind, its geometry against the menu's, and the trash

frontend/test/core/control_chrome_contrast_test.dart:
  - the bare glyph's pair: the menu's icon against the note itself,
    every swatch crossed with both brightnesses
```

# Task Checklist

1. Start from `main`; confirm `fvm flutter analyze` and
   `fvm flutter test` are green before the first edit, so the gate below
   is read against a baseline this change is the only thing to move.
2. `AppTheme`: the fill-less control entry, beside the four builders and
   documented the way they are — what it is for, and why it is not the
   global `iconButtonTheme` this class already refuses.
3. `ChecklistMenu`: `more_vert`, no `IconButtonTheme`, no `noteColour`,
   and both doc comments rewritten. Everything else — the root listener,
   `readOnly`, `SayWhyDisabled`, the tooltip and the semantic label —
   untouched.
4. The app bar drops the menu from `actions`.
5. `_Header` splits: `_Title` takes the padding, the field and B027's
   three figures; `_Header` keeps the strips and passes the three new
   parameters through.
6. `_Title` gains the stack and the menu at the first line box's right.
7. The clear button: its visibility, its pill, its clear-and-report, its
   step-in while the mode is on, and its refusal on a read-only note.
8. Docs, in the same pass as the code they describe.
9. Tests, then the gate.

# Boundaries

```yaml
the field itself:
  what: the TextField's maxLines, keyboardType, textInputAction,
    onEditingComplete, InputDecoration.collapsed, cursor, style and the
    three figures B027 stated
  why: every one of them is a decision B017, B026 or B027 recorded and
    editor-screen.md explains. Moving the field into _Title moves the
    code and changes none of the values; a title that stops offering a
    next key, or grows a 48dp floor again, is this task undoing them

ChecklistMenu's behaviour:
  what: the document-root listener, ChecklistCommand and its three
    entries, the hasChecked rule, the hide dialog, readOnly,
    SayWhyDisabled, the 'Checkbox options' tooltip and semantic label
  why: the task moves a control and restyles it. The tests find it by
    tooltip, which is how they keep working across the move - and it is
    also how a silent behaviour change would slip past them

_PinAndArchive and the app bar's chrome:
  what: actionsPadding, roundedActions on pin and archive, the bars'
    scroll surfaces
  why: B025 landed all of it four days ago and its own tests hold it.
    The app bar loses one entry from a list and nothing else

F067's territory:
  what: note_line_clear.dart, drawn_rows.dart, note_editor_style.dart,
    checklist_view.dart
  why: F067 is in-progress on the checklist line's own X and the + row.
    Its X is a bare glyph in a reserved column and is a different
    control; do not extract a shared widget, do not restyle it, and do
    not touch the files it is editing

the body's caret:
  what: _onTitleFocusChanged, and the one-caret rule B026 established
  why: the clear button is inside the title's focus, and a control that
    took focus would clear the body's selection a second time. An
    InkWell does not take focus on tap; nothing here may make it

B030's question:
  what: whether a read-only note should take a caret at all
  why: it is B030's, still in backlog. Here the title can still be
    focused on a trashed note, so the clear button appears there and has
    to refuse and say why. Do not pre-empt B030 by refusing the focus
```

# Definition of done

Every line below is run from the repository root.

```sh
cd frontend && fvm flutter analyze                      # no issues
cd frontend && fvm flutter test                         # all green
cd frontend && fvm dart format --set-exit-if-changed .  # nothing to fix

# the four below are run from the root, not from frontend/
# the menu's old glyph and the fill it no longer wears are gone
grep -rn "Icons.checklist" frontend/lib/                          # nothing
grep -n "noteColour" frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart   # nothing

# neither the code nor the doc still calls the app bar the menu's place
grep -n "app bar" frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart      # nothing
grep -n "appears in the app bar" frontend/doc/architecture/editor-screen.md                    # nothing
```

Plus, by hand on a device or emulator, because the overlap is the thing
no widget test reads as a picture: a checklist note with a one-line
title and with a three-line one, focused and unfocused, in both
brightnesses and on a coloured note.

# Risks

```yaml
- risk: the clear button empties the field and the note keeps its old
    title, because the controller write never reached onChanged
  shows_as: a test that clears the title and then reads the note back
    from the service, not one that reads the field

- risk: the field stops filling the width inside a Stack, so the title
    shrink-wraps its text and the right-edge anchor lands on the wrong
    column
  shows_as: the existing one-line and wrapped-title geometry tests, and
    a control whose fill does not end where the note's text ends

- risk: a 48dp control centred on a 30dp line box is clipped by the
    stack, so the top of the menu's touch target is lost
  shows_as: the menu's hit rect against its drawn rect

- risk: the two controls overlap on a short title, which is the case the
    step-in exists for and the one a three-line fixture never reaches
  shows_as: a one-line title with the mode on, checked as rects

- risk: the menu's route does not open from inside the editor's scroll
    container and its gesture wrappers, where the app bar had none of
    them
  shows_as: the existing menu tests, which tap it and read its entries

- risk: a bare glyph on a coloured note is dimmer than the note's own
    text, since M3's default icon-button foreground is onSurfaceVariant
    and the note's text is onSurface
  shows_as: the contrast pair, and by eye on a dark swatch

- risk: a new finder written as find.byIcon(Icons.more_vert) matches two
    controls once the editor screen carries the strip's overflow and the
    title's menu
  shows_as: an ambiguous-finder failure, immediately
