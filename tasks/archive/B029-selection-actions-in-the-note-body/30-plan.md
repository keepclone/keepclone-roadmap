# Plan

All line numbers are against `main` at `606c796`. `F066` and `F067` are
both in progress in `note_editor_screen.dart`: `F066` splits `_Header` into
a `_Title` and empties the app bar, `F067` works on the checklist line.
Neither touches the body wiring this task edits, but the file is shared —
start from `main` and expect a merge in `_Header`'s neighbourhood, not in
the editor's argument list.

# Analysis

```yaml
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  _hasASoftKeyboard (46-48): defaultTargetPlatform android/iOS, asked
    that way rather than of AppFlowy's PlatformExtension, which resolves
    through dart:io and cannot be overridden in a test
  the body's stack (349-371): _NoteScroll > HashtagLabelPicker >
    _UnderTheBars > Padding(16) > _TapNotice > RaiseKeyboardOnTap >
    AppFlowyEditor. HashtagLabelPicker sits outside _UnderTheBars on
    purpose - its card is placed in screen coordinates
  AppFlowyEditor (371-440): no contextMenuBuilder, no
    editorScrollController. editable: !readOnly (406),
    disableKeyboardService: readOnly && _hasASoftKeyboard (413)
  _onSessionChanged (205-220): a version from the account replaces the
    whole EditorState (ADR-0030), which is why _checkedSection and
    _markerTyping `follow` it rather than binding once
  _onTitleFocusChanged (240-250): focusing the title clears the body's
    selection, so anything driven by selectionNotifier goes with it
  _Header's title (1085-1105): a real TextField with no
    contextMenuBuilder, so it already draws
    AdaptiveTextSelectionToolbar.editableText

frontend/lib/notes/presentation/note_editor/note_editor_style.dart:
  noteEditorStyle (82-101) returns EditorStyle.desktop(...) on every
    platform, taking ThemeData rather than a BuildContext so it can be
    checked without pumping a tree - a property worth keeping
  its doc comment already names four .desktop() defaults that are wrong
    for a note. The mobile fields are the fifth case and are not
    parameters of that constructor at all

frontend/lib/notes/presentation/note_editor/widgets/hashtag_label_picker.dart:
  the template for everything positional here - a selectionNotifier
  listener moved in didUpdateWidget, a post-frame refresh because
  selectionRects() reads render objects that still describe the frame
  before the keystroke, and placement from editorState.selectionRects()

frontend/lib/notes/presentation/note_editor/note_editor_style.dart:543-570:
  noteCommandShortcutEvents keeps copyCommand, cutCommand, pasteCommand
  and selectAllCommand out of standardCommandShortcutEvents. All four
  are public CommandShortcutEvents with .execute(editorState)

appflowy_editor 6.2.0:
  desktop_selection_service.dart:322-366 - onSecondaryTapDown settles a
    selection (keeping a non-collapsed one whose node was hit, else a
    collapsed one at the tap) and then calls _showContextMenu
  desktop_selection_service.dart:492-535 - the package owns the overlay,
    the dismiss mask and the keyboard interceptor; the app supplies only
    the widget, and `position` is already global
  cut_command.dart - handleCut on a collapsed selection deletes the whole
    node, which is why cut is offered only on a range
  editor_style.dart:108-137 - .desktop() hardcodes magnifierSize,
    mobileDragHandleBallSize, mobileDragHandleWidth, dragHandleColor,
    enableHapticFeedbackOnAndroid and
    autoDismissCollapsedHandleDuration; none is a parameter
  editor_style.dart:139-171 - .mobile() takes every argument .desktop()
    takes, so nothing the app passes today has to move; only its defaults
    differ, and none of them is Material's figure
  mobile_selection_service.dart:229-246, 330-346 - the handles read
    editorState.editorStyle, and the collapsed handle is torn down after
    autoDismissCollapsedHandleDuration, which .desktop() sets to zero
  mobile_basic_handle.dart:280-330 - the Android ball is a ballWidth
    square with three corners rounded to half its side: Material's
    circle-with-one-square-corner, at twice mobileDragHandleBallSize.width
  mobile_magnifier.dart:18-60 - RawMagnifier, radius 40, magnification
    1.25, focal shift `size.height - 22`. Flutter's own figures
  default_text_span_decorator_for_attribute.dart:29-58 - what a link tap
    does today on every platform: the URL on a double tap, on ctrl/meta
    click, or when the editor is not editable; otherwise a 200ms timer
    that selects the link and calls showLinkMenu
  mobile_text_span_decorator_for_attribute.dart:24-60, 195-215 - the URL
    on a single tap, and a 500ms timer raising LinkEditForm, whose Done
    and Remove link both call editorState.apply
  editor_state.dart:399-406 - apply returns early when !editable, and
    editor.dart:375 sets editorState.editable from the widget
```

Four framework facts this plan rests on, all read off the pinned SDK
(3.32.0):

* **`AdaptiveTextSelectionToolbar` switches on `Theme.of(context).platform`**
  (`adaptive_text_selection_toolbar.dart:307-331`), not on `dart:io`. So it
  follows `defaultTargetPlatform` and is overridable in a test, unlike the
  selection service AppFlowy picks.
* **`getEditableButtonItems` returns an empty list while the clipboard
  status is `unknown`** and paste is offered
  (`editable_text.dart:2071-2077`). The toolbar therefore renders nothing
  until `ClipboardStatusNotifier.update()` has answered — and
  `Clipboard.hasStrings()` reaches `SystemChannels.platform`, which no test
  binding mocks, so an unmocked widget test sees `notPasteable`.
* **The enable rules live on `EditableTextState`, not in the builder**
  (`editable_text.dart:2518-2603`). Passing a non-null callback is what puts
  an entry in the list, so this app has to apply the same conditions the
  field applies or the two stop matching.
* **`ContextMenuController` is a static singleton** that removes any other
  shown menu on `show` (`context_menu_controller.dart:44-70`). Using it for
  the body means the title's toolbar and the body's can never both be up.

# Implementation Strategy

**One toolbar widget, two hosts.** A new
`widgets/note_selection_toolbar.dart` holds the widget both paths build:
it takes an `EditorState`, a `TextSelectionToolbarAnchors`, `readOnly`, a
`ClipboardStatus` and a `VoidCallback` to dismiss with, and returns
`AdaptiveTextSelectionToolbar.editable(...)`. It owns the enable rules and
the four command calls and nothing else, so it is drivable from a test with
no note, no database and no sync module — the way `MarkupToolbar` beside it
already is.

**The touch host is the framework's own.** A new
`widgets/selection_actions.dart` wraps the body, listens to
`editorState.selectionNotifier`, and shows and removes the toolbar through
a `ContextMenuController`. It is shaped after `HashtagLabelPicker`: the
listener is moved in `didUpdateWidget` because `ADR-0030` replaces the whole
`EditorState`, and the anchors are computed in a post-frame callback because
`selectionRects()` reads render objects. It owns a `ClipboardStatusNotifier`
and calls `update()` before each show. It goes where `HashtagLabelPicker`
goes — outside `_UnderTheBars` — and hides on any `ScrollNotification`.

**The desktop host is the package's.** `AppFlowyEditor` gains
`contextMenuBuilder:`, which returns the same widget from the `position` the
package hands it. The package owns that overlay, its dismiss mask and its
keyboard interceptor, so nothing else is needed for right-click.

**The two hosts are gated so only one is live.** `SelectionActions` is
enabled on `_hasASoftKeyboard`; the `contextMenuBuilder` is passed always,
because AppFlowy only consults it on the desktop selection service it picks
for itself.

**The anchors are built by hand from `selectionRects()`.** Union the rects —
they are already global — and give
`TextSelectionToolbarAnchors(primaryAnchor: (centre.dx, rect.top),
secondaryAnchor: (centre.dx, rect.bottom))`, which is the above/below pair
`TextSelectionToolbar` and `CupertinoTextSelectionToolbar` both read.
`TextSelectionToolbarAnchors.fromSelection` is not usable: it wants a
`RenderBox` and `TextSelectionPoint`s, which an AppFlowy selection does not
produce.

**The handles and the magnifier are figures, not a widget.**
`noteEditorStyle` gains two named booleans — `softKeyboard` and `readOnly` —
and picks the constructor from the first:

```dart
softKeyboard ? EditorStyle.mobile(...) : EditorStyle.desktop(...)
```

`.mobile()` is what brings the mobile link decorator, which is the point of
taking it; its own figures are not Material's, so all six are still passed
explicitly. The handle colour is
`theme.textSelectionTheme.selectionHandleColor ?? theme.colorScheme.primary`
— the expression Material's `buildHandle` evaluates. `_kHandleSize` is
private, so 22 is written as a literal beside the name it comes from;
`Magnifier.kDefaultMagnifierSize` is public and is used directly.

**A read-only note names its decorator, and that is the whole of the
read-only handling.** `textSpanDecorator: defaultTextSpanDecoratorForAttribute`
when `readOnly`, so the edit dialog cannot be raised on a note that cannot
be written — and that decorator's own `!editorState.editable` branch opens
the link on a single tap, which is the behaviour such a note should have.
Without it the dialog opens, takes an edit and silently drops it, because
`apply` returns early.

The function goes on taking `ThemeData` and no `BuildContext`, so all four
combinations stay checkable without pumping a tree. The screen supplies
both booleans; `_hasASoftKeyboard` stays where it is.

Shapes rejected:

```yaml
MobileFloatingToolbar as the touch host:
  why_not: it hands its builder only `rect.topCenter`, so the below-anchor
    has to be recomputed from selectionRects() anyway - and it requires an
    EditorScrollController passed into AppFlowyEditor, which under ADR-0030
    would have to be rebuilt every time a version replaces the EditorState.
    It draws nothing itself, so what is left after that is the debounce
a row this app designs, with its own icons and chrome:
  why_not: the maintainer's decision of 2026-09-09. An invented row on the
    most used screen reads as wrong however good it is
AdaptiveTextSelectionToolbar.buttonItems with a hand-built list:
  why_not: it would put the entry set, its order and the Android
    share-before-select-all rule in this app, where they would drift from
    the title's. `.editable` routes both through the same framework call
handlePaste, or the package's standardContextMenuItems:
  why_not: markdownToDocument. F062 removed those block types and F064
    keeps one door to fix rather than two
colouring the toolbar with the note:
  why_not: it is the platform's toolbar. Keep's is Android's and takes no
    note colour either
copyWith on .desktop(), to keep the desktop decorator:
  why_not: weighed first and reversed by the maintainer 2026-09-09. The
    desktop decorator is already live on Android and already raises the
    package's link menu on a tap, so keeping it preserves package UI
    rather than avoiding it - and the worse of the two for a phone
letting the edit dialog open on a read-only note:
  why_not: apply returns early when !editable, so it would take an edit
    and drop it. Naming the desktop decorator there costs one argument
    and removes the dialog outright
one decorator for both, chosen by platform only:
  why_not: read-only is the axis that decides whether an editing dialog
    may be offered at all, and it is not the platform's
handles in the caret's neutral, so the two agree:
  why_not: settled 2026-09-09. The title's handles are primary and the
    body's must match them; B027's caret keeps its own neutral, which is
    the mismatch a real TextField already has
disableSelectionService, to use Flutter's own handle widget:
  why_not: MobileSelectionServiceWidget takes no builder, so reaching
    materialTextSelectionControls.buildHandle means reimplementing
    hit-testing, dragging and selection extension - which is what ADR-0006
    keeps AppFlowy for
```

# Files to Modify

```yaml
frontend/lib/notes/presentation/note_editor/widgets/note_selection_toolbar.dart:
  - new. The AdaptiveTextSelectionToolbar.editable call, the enable rules
    mirrored from EditableTextState, the four command calls, and share
    through SystemChannels.platform. Its doc comment carries why the
    entries are not listed here

frontend/lib/notes/presentation/note_editor/widgets/selection_actions.dart:
  - new. The touch host: the selectionNotifier listener and its
    didUpdateWidget move, the post-frame anchor computation, the
    ContextMenuController, the ClipboardStatusNotifier, and the scroll
    that dismisses

frontend/lib/notes/presentation/note_editor/note_editor_style.dart:
  - noteEditorStyle takes softKeyboard and readOnly, picks the
    constructor from the first and the decorator from the second, and
    passes the six figures with the reason each one is that number
  - the doc comment gains the fifth wrong .desktop() default, what the
    two decorators actually do, and why a read-only note names one

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - the noteEditorStyle call site passes softKeyboard and readOnly
  - SelectionActions wraps the body beside HashtagLabelPicker, enabled on
    _hasASoftKeyboard and told whether the note is read-only
  - AppFlowyEditor gains contextMenuBuilder
  - the class doc comment's account of what a read-only note keeps

frontend/doc/architecture/editor-screen.md:
  - a section on what a selection offers: that both fields build their
    toolbar from EditableText.getEditableButtonItems, the two hosts and
    why they differ, what stays AppFlowy's, and that share is the first
    route note text leaves the app by other than the clipboard
  - a section on what a selection is drawn with: the six figures, where
    each comes from, and that the shape was already Material's
  - a trap for EditorStyle.desktop() hardcoding the mobile fields - the
    handles were invisible for exactly this reason, and the same paste
    would do it again
  - what a link tap does, per platform and per read-only, and that the
    edit dialog is kept off a read-only note because apply would drop
    its edit rather than refuse it
  - "A note that refuses edits keeps the keyboard down" (382-406): the
    bullet arguing the keyboard service costs nothing on Android because
    there is no copy affordance there. There is one now, and it is the
    reason the selection has to survive B030
  - a trap for the clipboard status gating the whole list

frontend/doc/architecture/editor.md:
  - "AppFlowy's clipboard never hands the decoder any HTML" (139-167):
    its last paragraph says this app passes neither hook. It passes
    contextMenuBuilder now, and paste still routes to pasteCommand

frontend/test/notes/note_editor_style_test.dart:
  - the handle and magnifier figures, per platform, read off the style
    with no widget tree
  - which decorator each of the four platform/read-only combinations
    carries

frontend/test/notes/note_selection_toolbar_test.dart:
  - new. The entries a selection raises, the caret's, the read-only set,
    and that each entry reaches the command it names

frontend/test/notes/note_editor_screen_test.dart:
  - a selection in the body raises the toolbar; collapsing and scrolling
    take it away; a right-click raises the desktop menu; the title and
    the body raise the same entries for the same selection
```

# Task Checklist

1. Start from `main`; confirm `fvm flutter analyze` and `fvm flutter test`
   are green before the first edit, so the gate below is read against a
   baseline this change is the only thing to move.
2. `noteEditorStyle`: the six mobile figures, and the doc comment. Done
   first, because it is the half that can be seen on a device without any
   of the rest, and it is what makes the toolbar's anchors land somewhere
   the user can also grab.
3. `note_selection_toolbar.dart`: the widget, the enable rules, the four
   commands, share.
4. `selection_actions.dart`: the touch host.
5. The screen: the wrapper, and `contextMenuBuilder`.
6. Docs, in the same pass as the code they describe — including the two
   existing pages this makes wrong.
7. Tests, then the gate.

# Boundaries

```yaml
the entry set, its order and its labels:
  what: which buttons appear, in what order, under what words
  why: they come from EditableText.getEditableButtonItems and
    MaterialLocalizations. Adding an entry, reordering one, or naming one
    in this app's own words is the thing the maintainer's decision
    forbids - and it is what makes the title and the body diverge again

the toolbar's own chrome:
  what: its surface, its shape, its elevation, its overflow button
  why: it is TextSelectionToolbar and DesktopTextSelectionToolbar. Do not
    theme it with the note's colour, do not wrap it in a Material, do not
    give it AppTheme's action builders. B025's reasoning is about
    controls on a bar and does not reach a platform popup

paste's route:
  what: pasteCommand
  why: the plain-text path emits one paragraph per line. handlePaste and
    standardContextMenuItems run markdownToDocument and make the block
    types F062 removed; F064 owns that mapping and needs one door

the selection service itself:
  what: disableSelectionService, and AppFlowy's handle and magnifier
    widgets
  why: this task changes the figures those widgets are drawn at, never
    which widget is drawn. Reaching Flutter's own handle means
    reimplementing hit-testing, dragging and selection extension, which is
    what ADR-0006 keeps AppFlowy for

the read-only note's decorator:
  what: textSpanDecorator: defaultTextSpanDecoratorForAttribute whenever
    readOnly, whatever the platform
  why: it is the whole of this task's read-only link handling. The mobile
    decorator's dialog writes through apply, which returns early on a
    note that refuses edits - so leaving it reachable there is an edit
    silently dropped, and this repository's rules name that outright

F063's territory:
  what: what a link tap *should* do, whether an app-owned sheet replaces
    the package's dialog, and what it says
  why: this task swaps one package decorator for another because the
    mobile one fits a phone better than the one already shipping. It does
    not design link UX, does not restyle LinkEditForm, does not translate
    it, and does not add url_launcher - it is already transitive

the caret:
  what: AppTheme.noteCaret and noteCaretWidth
  why: B027 chose a neutral 1dp bar over Material's 2dp accent, against
    Keep. The handles taking `selectionHandleColor ?? primary` is a
    decision about handles; it is not a reason to revisit the caret, and
    the mismatch between them is the one a real TextField already has

noteEditorStyle's signature:
  what: it takes ThemeData, not a BuildContext
  why: its doc comment says why - so the style can be checked directly,
    without pumping a widget tree, which is what the new figures test
    depends on. `ThemeData.textSelectionTheme` is reachable from it

the range selection on a read-only note:
  what: editable: !readOnly (406) stays, and nothing here may reach for
    disableSelectionService
  why: settled 2026-09-09. On Android B016 already drops the keyboard
    service on such a note, so this toolbar is the only way its text
    leaves it. B030 may take the caret; taking the selection is a
    decision this task has already spent

disableKeyboardService (413):
  what: the per-platform spend B016 made
  why: it is what keeps an inert keyboard off a trashed note, and it is
    unrelated to the toolbar. Do not widen it, do not narrow it because
    the toolbar now carries copy

_Header and the title:
  what: the TextField, its focus node, _onTitleFocusChanged
  why: the title already draws the framework's toolbar and needs no
    change. F066 is rewriting this region on its own branch; an edit here
    is a merge conflict for no gain

RaiseKeyboardOnTap and _TapNotice:
  what: both wrappers and their order in the stack
  why: B013 and the trash notice. The new wrapper goes outside
    _UnderTheBars beside HashtagLabelPicker, not between these two
```

# Definition of done

Every line below is run from the repository root.

```sh
cd frontend && fvm flutter analyze                      # no issues
cd frontend && fvm flutter test                         # all green
cd frontend && fvm dart format --set-exit-if-changed .  # nothing to fix

# the body's toolbar is the framework's, built through the framework's
# own entry list - not a row assembled here
grep -rn "AdaptiveTextSelectionToolbar.editable" frontend/lib/notes/    # found
grep -rn "AdaptiveTextSelectionToolbar.buttonItems" frontend/lib/       # nothing
grep -rn "ContextMenuButtonItem(" frontend/lib/                         # nothing

# paste goes the one way F064 can still fix
grep -rn "handlePaste\|standardContextMenuItems" frontend/lib/          # nothing

# the two hosts are wired
grep -n "contextMenuBuilder" frontend/lib/notes/presentation/note_editor/note_editor_screen.dart   # found
grep -n "SelectionActions(" frontend/lib/notes/presentation/note_editor/note_editor_screen.dart    # found

# the read-only selection was not taken while nobody was looking
grep -n "disableSelectionService" frontend/lib/                         # nothing

# the handles are drawn from the framework's figures, not the
# constructor's own, and the touch constructor is the one in use
grep -n "mobileDragHandleBallSize" frontend/lib/notes/presentation/note_editor/note_editor_style.dart   # found
grep -n "Magnifier.kDefaultMagnifierSize" frontend/lib/notes/presentation/note_editor/note_editor_style.dart  # found
grep -n "EditorStyle.mobile" frontend/lib/notes/presentation/note_editor/note_editor_style.dart         # found

# a note that refuses edits names the decorator with no editing dialog
grep -n "defaultTextSpanDecoratorForAttribute" frontend/lib/notes/presentation/note_editor/note_editor_style.dart  # found

# url_launcher is transitive and stays transitive
grep -n "url_launcher" frontend/pubspec.yaml                            # nothing

# the doc that said this app wires neither hook no longer says it
grep -n "this app passes neither" frontend/doc/architecture/editor.md   # nothing
```

Plus, by hand on a device or emulator, because no widget test reads a
popup as a picture: a word selected in the body and the same word in the
title, side by side, in both brightnesses and on a coloured note; the
caret tapped with something on the clipboard and with nothing; and a
trashed note.

# Risks

```yaml
- risk: the toolbar renders nothing at all, because the clipboard status
    is still `unknown` and paste is offered - which empties the whole list,
    not just paste
  shows_as: a widget test that selects a word and finds no toolbar, with
    SystemChannels.platform unmocked

- risk: the toolbar shows for a moment and is torn down again, because
    the anchors were read while the render objects still described the
    previous frame
  shows_as: an anchor at the selection's previous position, or a
    zero-size rect on the first show after a keystroke

- risk: both hosts go up on web-on-mobile, where defaultTargetPlatform is
    android and AppFlowy's PlatformExtension still says desktop, so the
    desktop selection service and the touch host are both live
  shows_as: a right-click menu and a selection toolbar on the same
    selection; ContextMenuController's singleton keeps them from
    overlapping but not from disagreeing

- risk: cut on a settled caret deletes the whole line, because
    handleCut's collapsed branch removes the node
  shows_as: the caret case, which must offer paste and select all and
    nothing else

- risk: the title and the body drift apart the first time somebody adds an
    entry to one of them
  shows_as: the test that makes one selection in each and compares what
    they raise - which is the claim, not a list of expected buttons

- risk: share sends the note's plaintext to another app and there is no
    way back from a wrong tap
  shows_as: nothing mechanical. It is Android's own entry on Android's own
    toolbar, offered exactly where the title offers it today

- risk: the toolbar is placed in the wrong overlay and lands offset by the
    note's 16dp inset and the app bar's height
  shows_as: a toolbar over the middle of the note rather than at the
    selection; editor-screen.md's "An overlay child is positioned in the
    overlay's coordinates" is the same trap one layer down

- risk: the handles are given their figures but stay invisible, because
    the style the editor builds is not the one that was changed - the
    screen calls noteEditorStyle inside build, so a second call site or a
    cached style would diverge
  shows_as: the figures test passes and the device shows nothing

- risk: .mobile()'s own defaults are taken for Material's, so the handles
    ship at 16 with a 2dp bar in cyan and the magnifier at 72x48
  shows_as: the figures test, which asserts the numbers rather than that
    a mobile style was built

- risk: switching the figures on a soft-keyboard platform makes the
    desktop editor draw handles it never had, because the gate was written
    against AppFlowy's PlatformExtension rather than defaultTargetPlatform
  shows_as: handles on Linux, where the desktop selection service draws a
    cursor and no handles at all - so more likely: nothing visible, and a
    test that cannot tell the two apart

- risk: the edit dialog reaches a read-only note, takes an edit and drops
    it, because the decorator was chosen by platform alone
  shows_as: the four-combination decorator test, and by hand on a trashed
    note with a link in it

- risk: the link dialog's own two text fields raise the toolbar this task
    adds, or its Remove link leaves a selection the toolbar then anchors
    to a run that no longer exists
  shows_as: a long press on a link in an editable note, by hand

- risk: link text is package English and the app is not translated yet, so
    'Edit link', 'Remove link' and 'Done' arrive untranslated
  shows_as: nothing mechanical. Accepted: F024 is internationalisation and
    F063 owns whether this dialog survives to be translated at all

- risk: the caret's handle now lingers and overlaps the toolbar's own
    anchor on a caret tap, since both sit under the same line
  shows_as: the caret case on a device; nothing mechanical reads it

- risk: the selection survives a version arriving under the editor, but
    the listener is still on the replaced EditorState, so the toolbar
    stays up over a document that no longer holds that text
  shows_as: didUpdateWidget's move, which HashtagLabelPicker already does
    and which a copy of this widget would be easy to write without
