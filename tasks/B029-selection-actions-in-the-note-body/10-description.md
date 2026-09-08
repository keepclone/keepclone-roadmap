# Answer a selection in the note the way the platform does

# Abstract

Select text in a note and nothing is offered, and nothing is drawn. The OS
popup — Cut, Copy, Paste, more — never appears in the body, and the two
drag handles that would let the selection be adjusted are painted
transparent at zero size.

# Context

The note body is not a Flutter text field. `AppFlowyEditor` renders its own
selection: `MobileSelectionServiceWidget` builds the two drag handles and
the magnifier itself, and the text is fed by an IME delta stream rather than
by an `EditableText`. There is therefore no `TextSelectionControls` for the
platform to hang its popup on, and no `contextMenuBuilder` reaches the touch
path at all.

**And it builds those handles invisible.** `noteEditorStyle` calls
`EditorStyle.desktop(...)` on every platform
(`note_editor_style.dart:83`), and that constructor hardcodes every mobile
field:

```dart
// appflowy_editor-6.2.0/.../style/editor_style.dart:129-133
magnifierSize                 = Size.zero,
mobileDragHandleBallSize      = Size.zero,
mobileDragHandleWidth         = 0.0,
enableHapticFeedbackOnAndroid = false,
dragHandleColor               = Colors.transparent,
```

So on Android the handles exist as hit targets — the service extends their
touch rect deliberately — and paint nothing, the caret's own handle is
dismissed on the next tick (`autoDismissCollapsedHandleDuration` is zero),
and there is no magnifier. A selection can be made and then not adjusted,
which is the same defect as the missing toolbar one layer down.

The package's answer is two opt-in wrappers, and this app wires neither:

```yaml
touch:
  widget: MobileFloatingToolbar
  where:  toolbar/mobile/mobile_floating_toolbar/
  note:   the app supplies `toolbarBuilder`; the package ships no default row
desktop_and_web:
  hook:   AppFlowyEditor(contextMenuBuilder: ...)
  where:  desktop_selection_service.dart:496 returns early when it is null
  note:   NoteEditorScreen passes none, so right-click on a selection does
          nothing
```

Hardware `Ctrl/Cmd+C`, `X` and `V` do work. They arrive as
`standardCommandShortcutEvents`, which `noteCommandShortcutEvents` keeps
(`note_editor_style.dart:565`), so this is a touch and right-click gap
rather than a clipboard one.

**The title makes the gap visible.** `_Header`'s title is a real
`TextField`, so selecting in it raises the OS popup as usual. One note, two
fields, and only one of them answers a selection.

This was seen once and never written down: `B016`'s result says
*"AppFlowy's mobile copy affordance (`MobileToolbarV2`) is not built here
anyway"*, in an argument about the keyboard, and nothing followed.

## What was settled on 2026-09-09

**The body renders the platform's own toolbar, not a row this app
designs.** The maintainer's reading: an invented row is *"immediately
offsetting on one of the most used screens of the app"*. Flutter's
`AdaptiveTextSelectionToolbar` is that toolbar as a plain widget, so the
body can draw the same thing the title already draws — `TextSelectionToolbar`
with its `⋮` overflow on Android, `DesktopTextSelectionToolbar` on Linux and
web — and `AdaptiveTextSelectionToolbar.editable` builds its entries through
`EditableText.getEditableButtonItems`, the same call a `TextField` makes. The
set, the order, the labels and the per-platform conditions are therefore the
framework's, and the two fields in one note stop disagreeing by construction
rather than by being kept in step.

What that settles, entry by entry:

```yaml
entries:      the framework's, per platform. Android: cut, copy, paste,
              share, select all. Linux and web: cut, copy, paste, select all
caret:        a settled caret offers paste and select all, and no cut or
              copy - which is what a TextField does, and the only way to
              paste into a note on a phone at all
share:        wired. Flutter reaches it through SystemChannels.platform
              ('Share.invoke') with no dependency, and the title offers it
              today, so the body offering it is what makes the two match
paste:        runs `pasteCommand` - the handler ctrl+V already runs, whose
              plain-text path emits one paragraph per line and can make no
              block type. Deliberately not the package's `handlePaste`,
              which runs `markdownToDocument` and makes the quotes, lists
              and code blocks `F062` removed; `F064` keeps one door to fix
read_only:    the framework's read-only set - copy, select all, and share on
              Android. Cut and paste are gone, as they are in a
              `readOnly: true` field
lookup_web:   null. Both are iOS-only in the framework, and iOS is `F037`
```

**Read-only is a constraint on `B030`, and it is deliberate.** A note in the
trash or frozen by sync keeps its range selection, because on Android
`B016` drops the keyboard service on such a note and takes `Ctrl+C` with it —
this toolbar is then the only way to get a trashed note's text out without
restoring it first. `B030` may take the caret; it may not take the
selection.

**The handles and the magnifier are the platform's too, by their figures
rather than by their widget.** Folded in on 2026-09-09, once the finding
above turned "AppFlowy's handles look different" into "there are no
handles". AppFlowy's Android handle is already Material's geometry — a
circle with one square corner, oriented up-right on the left handle and
up-left on the right — and its `MobileMagnifier` is a copy of Flutter's:
the same `RawMagnifier`, the same radius 40, the same 1.25 magnification
and the same 22dp focal shift. What is wrong is every number, and every
number is settable:

```yaml
handle_size:   Size(11, 11) - the ball is drawn at twice its width, and
               Material's `_kHandleSize` is 22
handle_colour: theme.textSelectionTheme.selectionHandleColor, falling back
               to colorScheme.primary - the exact expression Material's
               `buildHandle` evaluates, so the body's handles are the
               title's handles by construction rather than by being kept
               in step. The caret stays B027's neutral 1dp bar: that is
               the same mismatch a real `TextField` has
vertical_bar:  none. Material draws no bar up the line edge, and
               `mobileDragHandleWidth` is already 0
caret_handle:  shown, and left up. Android's lingers; ours is dismissed on
               the next tick
haptics:       on, which is Android's own behaviour
magnifier:     Magnifier.kDefaultMagnifierSize
```

**`EditorStyle.mobile()` on a touch platform, and the link behaviour it
brings is wanted.** Preparation first read that constructor's
`textSpanDecorator` swap as a trap and planned around it with `copyWith`.
Reading the decorator this app uses *today* settles it the other way:
`defaultTextSpanDecoratorForAttribute` is already live on Android, and a
single tap on a link there already selects it and raises the package's
desktop **link menu** 200ms later. This is not a choice between owned UI
and package UI; it is a choice between two pieces of package UI, and the
mobile one fits a phone:

```yaml
today, on a phone:
  tap:        after 200ms, selects the link and opens the desktop link menu
  double_tap: opens the URL
  long_press: nothing
with .mobile():
  tap:        opens the URL - which is what Keep does
  long_press: the package's Edit link dialog, offering edit and remove
```

Maintainer decision, 2026-09-09: take it. Some link UX now beats none, and
`F063` can still replace it — it owns the question either way, and it
inherits a better starting point than the one it would have had.

**The one hole the swap opens is closed here rather than documented.** The
edit dialog writes through `editorState.apply`, which returns early when
the editor is not editable — so on a trashed or frozen note the dialog
would open, take an edit, and silently do nothing, which is the failure
this repository's rules name outright. A read-only note is therefore given
`defaultTextSpanDecoratorForAttribute` explicitly. That decorator's own
`!editorState.editable` branch opens the link on a single tap and raises no
menu at all, which is exactly what a note you may read and not write should
do.

**`.mobile()`'s own defaults are not Material's**, so the figures above are
still passed explicitly: its ball is 8 (drawn 16, against Material's 22),
it draws a 2dp bar Material has none of, its magnifier is 72×48 rather than
77.37×37.9, and its handle colour is a fixed cyan.

**What stays AppFlowy's, because there is no lever.**
`MobileSelectionServiceWidget` constructs `MobileSelectionHandle` directly
and takes no builder, so Flutter's literal handle widget is reachable only
behind `disableSelectionService: true` and a reimplementation of
hit-testing, dragging and selection extension — which is what `ADR-0006`
keeps AppFlowy for. What lands is the same shape at the same size in the
same colour, not the same object.

**Share is the first route note text leaves this app by other than the
clipboard.** It is user-initiated, client-side and never touches the wire,
so `ADR-0001` and `ADR-0011` are untouched; it is named here because
nothing else in `doc/security.md` records what may leave the device.

# Goal

**A selection in the note behaves the way the platform's does, wherever the
note is being read.** Text selected by touch is drawn with handles that can
be seen and dragged, over a magnifier that shows what is under the finger,
and raises the same toolbar the title raises with the same entries in the
same order; a right-click on desktop or web raises the same menu a text
field does. Nothing about any of it is this app's own design.

# Acceptance Criteria

```yaml
- given: a note with text, on a touch platform
  when:  a word is selected
  then:  the platform's text-selection toolbar appears at the selection,
         and copy puts the selected text on the clipboard

- given: a note with text, on a touch platform
  when:  a word is selected
  then:  a handle is drawn at each end of it, at Material's size and in
         the colour a `TextField`'s handles take, and dragging one moves
         that end of the selection

- given: a handle is being dragged
  when:  the finger is over the text
  then:  the magnifier is showing what is under it

- given: a caret in the body
  when:  it is placed
  then:  its own handle is drawn under it and stays until the selection
         moves - it is not dismissed on the next frame

- given: a note with text, on a touch platform
  when:  the caret is tapped where it already sits
  then:  the toolbar offers paste and select all, and neither cut nor copy

- given: that toolbar is showing
  when:  the selection collapses, or the note is scrolled
  then:  the toolbar goes

- given: a note with text, on desktop or web
  when:  a selection is right-clicked
  then:  the desktop menu appears with the same actions

- given: one selection, and the same platform
  when:  it is made in the title and then in the body
  then:  both raise the same entries, in the same order, under the same
         labels - because both are built from
         `EditableText.getEditableButtonItems`

- given: a note this device may write, on a touch platform
  when:  a link in it is tapped once
  then:  the link opens, and no menu is raised

- given: a note in the trash, or one sync has frozen
  when:  a link in it is long-pressed
  then:  no edit dialog appears - the note offers no edit it cannot make

- given: a note in the trash, or one sync has frozen
  when:  a run of it is selected
  then:  copy and select all are offered, and share on Android; cut and
         paste are not

- given: any entry that writes into the note
  when:  it is used
  then:  the note holds only the block types `F062` allows - paragraphs and
         H1/H2 lines - and no quote, list, code block or table
```

- Widget tests drive a selection and the toolbar it raises, rather than
  asserting a wrapper is present.
- A test reads the handle and magnifier figures off `noteEditorStyle`,
  which takes `ThemeData` and needs no widget tree - so it fails if the
  editor is ever built with a style whose mobile fields are the desktop
  constructor's zeroes again.
- A test drives the four combinations of platform and read-only and reads
  which decorator the style carries, so the read-only note's cannot be
  lost to a later edit.
- `frontend/doc/architecture/editor-screen.md` says what a selection offers,
  that both fields build it from the same framework call, and what stays
  AppFlowy's. `B016`'s paragraph there — which argues the keyboard service
  costs nothing on touch because there is no copy affordance — is corrected
  in the same pass, because after this there is one.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-09-08: selecting text in a note
  opens no cut/copy/more popup
- Maintainer decision, 2026-09-09: *"I prefer it renders the OS default
  interaction design for text. The UX is otherwise immediately offsetting on
  one of the most used screens of the app."*
- `appflowy_editor-6.2.0/.../selection/mobile_selection_service.dart` — the
  touch selection service draws handles and a magnifier, and offers no
  toolbar hook
- `appflowy_editor-6.2.0/.../selection/desktop_selection_service.dart:492` —
  `_showContextMenu` returns immediately when `contextMenuBuilder` is null,
  and inserts the builder's widget into the root overlay itself
- `grep -rn "MobileFloatingToolbar\|contextMenuBuilder" frontend/lib` —
  empty
- `flutter/lib/src/material/adaptive_text_selection_toolbar.dart:298-332` —
  the build switches on `Theme.of(context).platform`: `TextSelectionToolbar`
  on Android, `DesktopTextSelectionToolbar` on Linux and Windows
- `flutter/lib/src/widgets/editable_text.dart:2057-2109` —
  `getEditableButtonItems`, including that share precedes select all on
  Android, and that the whole list is empty while `clipboardStatus` is
  `unknown`
- `flutter/lib/src/widgets/editable_text.dart:2518-2603` — the
  `cutEnabled`/`copyEnabled`/`pasteEnabled`/`selectAllEnabled`/`shareEnabled`
  rules a field applies, which the body has to apply too
- `flutter/lib/src/widgets/editable_text.dart:2817-2827` — `shareSelection`
  is `SystemChannels.platform.invokeMethod('Share.invoke', text)`, so share
  costs no dependency
- `flutter/lib/src/widgets/context_menu_controller.dart:30-70` — the
  framework's own host: root overlay, one menu at a time, themes captured
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart:565` —
  `noteCommandShortcutEvents` keeps the standard copy, cut and paste
  shortcuts, so the hardware path is intact
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart:83` —
  `EditorStyle.desktop(...)`, built on every platform
- `appflowy_editor-6.2.0/.../style/editor_style.dart:129-133` — what
  `.desktop()` hardcodes, and `:139-171` `.mobile()`'s own defaults, which
  are not Material's figures either
- `appflowy_editor-6.2.0/.../style/default_text_span_decorator_for_attribute.dart:29-58`
  — what a link tap does *today*, on every platform: the URL on a double
  tap or when the editor is not editable, and otherwise `showLinkMenu`
- `appflowy_editor-6.2.0/.../style/mobile_text_span_decorator_for_attribute.dart:24-60,
  195-215` — the URL on a single tap, and a long press raising
  `LinkEditForm`, whose Done and Remove link both call
  `editorState.apply`
- `appflowy_editor-6.2.0/lib/src/editor_state.dart:399-406` — `apply`
  returns early when the editor is not editable, which is why the dialog
  would fail silently on a read-only note rather than corrupt one
- `appflowy_editor-6.2.0/.../selection/mobile_selection_service.dart:229-246,
  330-346` — the handles read `editorStyle` and the collapsed one is
  dismissed after `autoDismissCollapsedHandleDuration`
- `appflowy_editor-6.2.0/.../render/selection/mobile_basic_handle.dart:280-330`
  — the Android ball: a square of `ballWidth` with three corners rounded to
  half its side, which is Material's circle-with-one-square-corner
- `appflowy_editor-6.2.0/.../selection/mobile_magnifier.dart:18-60` — the
  same `RawMagnifier`, radius 40, 1.25 magnification and 22dp focal shift
  Flutter's own uses
- `flutter/lib/src/material/text_selection.dart:17, 75-107` — `_kHandleSize`
  is 22 and the handle colour is
  `TextSelectionTheme.of(context).selectionHandleColor ?? colorScheme.primary`
- `flutter/lib/src/material/magnifier.dart:277-287` —
  `Magnifier.kDefaultMagnifierSize`, `_borderRadius` 40, `_magnification`
  1.25, `kStandardVerticalFocalPointShift` 22
- Maintainer decision, 2026-09-09: the handles are folded into this task,
  and take `selectionHandleColor ?? primary` rather than the caret's neutral
- `B016`'s `50-result.md` — the absence noted in passing and never filed
- `F064`'s description — the context-menu paste route and what it makes
