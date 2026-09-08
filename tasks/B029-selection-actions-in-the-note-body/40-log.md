# Log

## Baseline, before the first edit

`main` at `113b6ce` — the plan was written against `606c796`, so `F066`
and `F067` have landed in `note_editor_screen.dart` since. The branch is
cut from `113b6ce`.

```text
fvm flutter analyze                     No issues found!
fvm flutter test                        +1930: All tests passed!
fvm dart format --set-exit-if-changed   Formatted 310 files (0 changed)
```

Nothing in the tree to explain away, so every line the gate moves is this
change's.

## The plan's clipboard fact is true and unreachable

The plan rests on `getEditableButtonItems` returning an empty list "while
the clipboard status is `unknown` and paste is offered", and treats that as
the reason the touch host must answer the clipboard before showing anything.
The guard reads `if (onPaste == null || clipboardStatus != unknown)`. But
the plan also requires mirroring `EditableTextState.pasteEnabled`, which is
`!readOnly && clipboardStatus == pasteable` — so while the status is
unknown, `onPaste` is already null and the list builds normally. A faithful
implementation can never reach the empty-list branch.

What actually happens is milder and still wrong: the row appears without
Paste and grows one when the clipboard answers, moving every button beside
it. A test asserting the empty list failed for exactly this reason, which is
how it was found.

Corrected rather than worked around: `NoteSelectionMenu` renders nothing
while the status is unknown, so the popup is briefly absent instead of
briefly wrong. The trap page says both halves, because reading the
framework's own guard and concluding the problem is handled is the mistake.

## The desktop host had no clipboard to pass, so the ownership moved

The plan puts the `ClipboardStatusNotifier` in `SelectionActions` and has
`NoteSelectionToolbar` take a `ClipboardStatus`. `SelectionActions` is the
touch host only; the plan does not say what the package's
`contextMenuBuilder` passes, and there is nothing there to pass — a
`contextMenuBuilder` is called synchronously from the right-click. Inventing
`pasteable` there would have put Paste on a desktop menu over an empty
clipboard while the title's menu, one field away, left it off, which the
acceptance criteria forbid outright.

`NoteSelectionMenu` is the resolution: one stateful widget owning the
notifier, built by both hosts. `NoteSelectionToolbar` keeps the injected
status the plan gave it and stays a pure function of its inputs, which is
what makes the entry sets testable with no editor at all.

## A caret is not a re-tapped caret, and only the notifier can tell them apart

The acceptance criteria want both "the toolbar goes when the selection
collapses" and "a caret tapped where it already sits offers paste and select
all". Showing on every selection change gives the second and breaks the
first — every tap into text would raise a Paste popup, which is not what a
`TextField` does and not what Keep does.

Both arrive as one assignment to `selectionNotifier`. What separates them:
AppFlowy's `_onTapUpAndroid` re-assigns the *same* `Selection` on the second
tap, `PropertyValueNotifier` fires on every assignment whether or not the
value changed, and `updateSelectionWithReason` marks a tap
`SelectionUpdateReason.uiEvent` where a transaction's own re-assignment is
`transaction`. The pair is the signal, and `SelectionActions` decides at
notification time rather than in the deferred refresh, because the previous
value is gone by then.

## A widget test always drives the desktop selection service

`SelectionServiceWidget` picks between the two services on
`PlatformExtension.isDesktopOrWeb`, which resolves through `dart:io` — so a
test host is always "desktop", however `defaultTargetPlatform` is
overridden. Both hosts are therefore live in every widget test: the touch
one because `_hasASoftKeyboard` reads `defaultTargetPlatform`, the package's
because it picked the desktop service. That is the same disagreement the
plan's risk list predicts for mobile web, and it is what lets one test file
exercise both. Written down on the editor-screen page rather than left for
the next person to rediscover.
