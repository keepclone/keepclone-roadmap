# Result

## Commit

```
feat(editor): answer a selection in the note the way the platform does

A selection in the body offered nothing and was drawn with nothing. The
popup is now Flutter's own, built through the same call a TextField
makes, so the note's two fields cannot disagree about what a selection
offers; and the handles and the magnifier are drawn at Material's
figures rather than at the zeroes EditorStyle.desktop() hardcodes on
every platform.

Two hosts, because AppFlowy has a hook on one platform and none on the
other: a ContextMenuController on touch, the package's own
contextMenuBuilder on desktop and web. Both build one widget, so both
answer the same selection the same way. Paste stays on pasteCommand, so
a note still holds only the block types it allows.

A note that refuses edits keeps copy, select all and share, and is given
the link decorator with no editing dialog -- the mobile one writes
through apply, which would take an edit on a trashed note and drop it.

Closes B029
```

## Summary

The note's body is not a `TextField`, so nothing in it answered a
selection: no popup on touch, none on right-click, and — found during
preparation — no visible drag handles and no magnifier either, because
`EditorStyle.desktop()` was being built on every platform and hardcodes
all six mobile fields to zero.

Both halves are fixed by taking the platform's own answer rather than
designing one. The popup is `AdaptiveTextSelectionToolbar.editable`,
whose entries come from `EditableText.getEditableButtonItems` — the call
the title's `TextField` already makes — so the two fields of one note
agree by construction. The handles are AppFlowy's widgets at Material's
numbers.

Where to look first: `note_selection_toolbar.dart` holds the enable
rules, mirrored one for one from `EditableTextState`; `selection_actions.dart`
holds the touch host and the rule that separates a caret from a re-tapped
caret; `note_editor_style.dart` holds the six figures and the decorator
choice.

## Changes

```yaml
frontend/lib/notes/presentation/note_editor/widgets/note_selection_toolbar.dart:
  new: NoteSelectionToolbar, the popup itself — the framework's toolbar,
    the enable rules restated against an EditorState, the four command
    calls and share through SystemChannels.platform. A pure function of
    its inputs, drivable with no note, database or sync module.
  new: NoteSelectionMenu, which owns the ClipboardStatusNotifier and
    renders nothing until it has answered. Built by both hosts, so
    neither can reach a different conclusion about paste.

frontend/lib/notes/presentation/note_editor/widgets/selection_actions.dart:
  new: the touch host. Watches selectionNotifier, decides at notification
    time whether the popup is wanted (a range always; a caret only when
    re-tapped where it sat), computes the anchors post-frame because
    selectionRects reads render objects, and shows through the
    framework's ContextMenuController. Hides on a scroll, on the
    selection collapsing, on the EditorState being replaced, and on the
    note turning read-only.

frontend/lib/notes/presentation/note_editor/note_editor_style.dart:
  noteEditorStyle now takes softKeyboard and readOnly. The first picks
    EditorStyle.mobile() over .desktop() and passes all six mobile
    figures explicitly; the second picks the link decorator. Two new
    constants carry the numbers that have no public name:
    noteSelectionHandleSize (Material's private _kHandleSize) and
    noteCollapsedHandleLinger. The doc comment gains the fifth wrong
    .desktop() default and what each decorator does.

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  SelectionActions wraps the body beside HashtagLabelPicker, enabled on
    _hasASoftKeyboard; AppFlowyEditor gains contextMenuBuilder; the
    noteEditorStyle call site passes both booleans.

frontend/doc/architecture/editor-screen.md:
  new: "What a selection in the note offers" — the rules, the two hosts
    and why they differ, the mobile-web disagreement, and share as the
    first route note text leaves the app by.
  new: "What a selection in the note is drawn with" — the six figures and
    where each comes from.
  new: "What a link tap does, and what a read-only note is spared".
  new traps: "The popup is held back until the clipboard has answered",
    "EditorStyle.desktop() hardcodes every mobile field".
  corrected: "A note that refuses edits keeps the keyboard down" no
    longer argues the keyboard service costs nothing on touch because
    there is no copy affordance there. There is one now, and it is why
    the selection has to survive B030.

frontend/doc/architecture/editor.md:
  corrected: "AppFlowy's clipboard never hands the decoder any HTML" said
    this app passes neither hook. It passes contextMenuBuilder now, and
    both routes still run pasteCommand.

frontend/test/notes/note_editor_style_test.dart:
  the six figures read off the style with no widget tree, that a desktop
    note keeps the desktop figures, and which decorator each of the four
    platform/read-only combinations carries.

frontend/test/notes/note_selection_toolbar_test.dart:
  new. The entry sets — a range, a caret, an empty clipboard, a
  whole-note selection, an empty note, a whitespace run, and the
  read-only pair — what each entry actually does, and that the popup is
  withheld until the clipboard answers.

frontend/test/notes/note_editor_screen_test.dart:
  new group. A run raises the popup; collapsing and scrolling take it
  away; a re-tapped caret raises it with paste and select all; a trashed
  note offers copy, share and select all; a right-click raises the same
  widget; and the title and the body raise the same entries for the same
  selection.
```

## Tests

```text
cd frontend && fvm flutter analyze                      No issues found!
cd frontend && fvm flutter test                         +1963: All tests passed!
cd frontend && fvm dart format --set-exit-if-changed .  Formatted 313 files (0 changed)
cairn arch check                                        no findings
```

Baseline before the first edit was `+1930` green, so the 33 new tests are
the whole of the difference and nothing existing moved.

Every grep in the plan's done gate passes. One reads as a hit and is
not: `grep -rn "handlePaste\|standardContextMenuItems" frontend/lib/`
matches a doc comment in `note_selection_toolbar.dart` saying paste is
deliberately *not* routed through `handlePaste`. There is no call.

**Not checked, and it needs a device.** No widget test reads a popup as a
picture, and no test on a Linux host exercises the touch selection
service at all — `PlatformExtension` resolves through `dart:io`, so a
test always gets the desktop one. What is still open by hand, as the plan
asks:

- a word selected in the body and the same word in the title, side by
  side, in both brightnesses and on a coloured note
- the two drag handles: visible, draggable, at Material's size, in the
  title's colour, with the magnifier under the finger
- the caret tapped with something on the clipboard and with nothing
- a trashed note, and a link in one long-pressed
- a link in an editable note tapped once

## Documentation

Updated in the same pass as the code: two new sections and one new
subsection on `editor-screen.md` with two traps, and the two existing
paragraphs this change made wrong — `B016`'s keyboard-service argument
there, and the clipboard trap on `editor.md`.

Deliberately left alone:

- **No ADR.** Nothing here was settled with the user during execution;
  the decisions were settled during preparation and are recorded in this
  task. Taking the platform's own toolbar is the opposite of a new
  decision — it removes one.
- **`doc/security.md`** names share as a route text may leave the device
  in the architecture page rather than in the threat model. It is
  user-initiated and client-side, so nothing about what the server can
  learn changed; a threat-model entry for it is a judgement for the
  maintainer, and is listed below rather than made here.

## Follow-up

```yaml
- what: doc/security.md records nothing about what may leave the device
  why:  share is the first such route, and the page is about what the
        server can learn. Whether the threat model should grow a section
        on client-side egress is the maintainer's call
- what: the mobile-web disagreement between defaultTargetPlatform and
        AppFlowy's PlatformExtension
  why:  a right-click on a phone browser can raise the package's menu
        while the touch host is live. ContextMenuController keeps them
        from overlapping, and it is documented, but nothing tests it
- what: LinkEditForm arrives in package English
  why:  F024 is internationalisation and F063 owns whether that dialog
        survives to be translated at all
- what: B030 now has a constraint it did not have
  why:  the range selection on a read-only note is load-bearing on
        Android. Recorded in editor-screen.md, not in B030's own record
```
