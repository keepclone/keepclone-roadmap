# Offer cut, copy and paste on a selected run of the note

# Abstract

Select text in a note and nothing is offered. The OS popup — Cut, Copy,
Paste, more — never appears in the body, and nothing takes its place.

# Context

The note body is not a Flutter text field. `AppFlowyEditor` renders its own
selection: `MobileSelectionServiceWidget` draws the two drag handles and the
magnifier and nothing else, and the text is fed by an IME delta stream
rather than by an `EditableText`. There is therefore no
`TextSelectionControls` for the platform to hang its popup on, and no
`contextMenuBuilder` reaches the touch path at all.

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

**Paste is the entry that is not free.** `F064` reads the same two hooks
from the other side and warns that the context-menu route is the worse of
the two: its plain-text path runs `markdownToDocument`, which makes quotes,
lists and code blocks out of markdown-looking text — exactly the block types
`F062` removed from a note. A paste entry wired the obvious way would
reopen that. It is not a dependency (copy and cut owe `F064` nothing) but it
decides what paste may be wired to.

# Open Questions

```yaml
which_entries:
  question: what the row carries beyond cut, copy and paste - select all,
    share, web search, and whether "more" is offered at all
  why_open: Keep gets Android's own popup and its entries come from the
    platform; a drawn row has to choose them, and every entry chosen here
    is one this app then maintains
paste_before_F064:
  question: whether paste is in the first version of this row, and by which
    path
  why_open: the package's own paste handler is the one `F064` says makes
    blocks a note cannot hold. Copy and cut can ship without it
two_popups_in_one_note:
  question: whether the title keeps the OS popup while the body gets a drawn
    one, or the two are made to match
  why_open: making them match means either drawing the title's too or
    giving up the platform's, and both cost more than the gap does
read_only_notes:
  question: what a note that refuses edits offers, once `B030` decides
    whether it has a selection at all
  why_open: copying is the one thing such a note is for, so if `B030`
    removes the selection this row has to answer differently there
```

# Goal

**A selection in the note answers, wherever the note is being read.** Text
selected by touch offers at least cut, copy and paste, on a row this app
draws; a right-click on a selection on desktop offers the same. What the row
offers is decided against Google Keep rather than against the package's
defaults.

# Acceptance Criteria

```yaml
- given: a note with text, on a touch platform
  when:  a word is selected
  then:  a row of actions appears near the selection, and copy puts the
         selected text on the clipboard

- given: that row is showing
  when:  the selection collapses to a caret, or the note is scrolled away
         from the selection
  then:  the row goes

- given: a note with text, on desktop or web
  when:  a selection is right-clicked
  then:  the same actions are offered

- given: any entry that writes into the note
  when:  it is used
  then:  the note holds only the block types `F062` allows - paragraphs and
         H1/H2 lines - and no quote, list, code block or table
```

- A widget test drives a selection and the row it raises, rather than
  asserting the wrapper is present.
- `frontend/doc/architecture/editor-screen.md` says what a selection offers
  and why the body's row is drawn while the title's is the platform's.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-09-08: selecting text in a note
  opens no cut/copy/more popup
- `appflowy_editor-6.2.0/.../selection/mobile_selection_service.dart` — the
  touch selection service draws handles and a magnifier, and offers no
  toolbar hook
- `appflowy_editor-6.2.0/.../selection/desktop_selection_service.dart:496` —
  `_showContextMenu` returns immediately when `contextMenuBuilder` is null
- `appflowy_editor-6.2.0/.../toolbar/mobile/mobile_floating_toolbar/` — the
  opt-in wrapper, whose `toolbarBuilder` the app must supply
- `grep -rn "MobileFloatingToolbar\|contextMenuBuilder" frontend/lib` —
  empty
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart:565` —
  `noteCommandShortcutEvents` keeps the standard copy, cut and paste
  shortcuts, so the hardware path is intact
- `B016`'s `50-result.md` — the absence noted in passing and never filed
- `F064`'s description — the context-menu paste route and what it makes
