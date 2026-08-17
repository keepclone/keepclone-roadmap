# Give every icon-only control an accessibility label

# Abstract

Icon-only buttons announce themselves as "button" and nothing else

# Context

A tooltip is not a label. Flutter's `Tooltip` sets `SemanticsProperties.
tooltip`, which the Android engine hands to `AccessibilityNodeInfo.
setTooltipText()` on API 28 and above — a field separate from the node's
name. So an `IconButton` whose only description is its `tooltip:` reaches
the accessibility tree with an empty content description, and a screen
reader has nothing to say about it but "button".

The client has 31 `tooltip:` arguments across 12 presentation files. Two of
them pair the tooltip with a `semanticLabel`, and both are places where the
author stopped and thought about it — `SyncStatusIcon` and `NoteCard`'s
attention marker, which carry the same comment in slightly different words:
"a state only a sighted user can read is not a state the app has reported".
The remaining 29 were written the ordinary way and carry no name at all.

So this is not a missing decision. The rule is already in
`frontend/CLAUDE.md` ("use the `Semantics` widget to provide clear,
descriptive labels for UI elements"), and the pattern that satisfies it is
already in the codebase twice. What is missing is the other 29 applications
of it.

The controls affected are the ones a user reaches for constantly: pin and
archive in the editor's app bar, the whole editor bottom bar (add, colour,
formatting, undo, redo, more), every button on the markup strip, the notes
list's column, sort and account buttons, the pin and archive on each card,
the trash card's restore and delete-forever, and the rename/delete controls
on the labels screen. The list's floating action button — the control that
creates a note — is a step worse: it has no `tooltip` either, so there is
nothing to promote.

Found while executing `D007`. The on-device check cannot ask for these
controls by name, and locates them by counting along a bar instead; that
workaround can be deleted once this lands, which is a second, smaller
reason to do it.

# Goal

Every control a user can act on names itself to a screen reader, so the app
follows the accessibility rule it already documents.

# Acceptance Criteria

- Every icon-only control in `lib/**/presentation/` publishes an
  accessibility label, including the notes list's floating action button,
  which today has no tooltip to derive one from.
- A control whose meaning changes with its state says which state it is in,
  the way the existing tooltips already do — "Pin" against "Unpin",
  "Archive" against "Unarchive".
- `uiautomator dump` shows a non-empty `content-desc`, and no `NAF` flag, on
  the buttons of the notes list, the editor, the markup strip and the trash.
- The two existing `semanticLabel` uses are left as the pattern the rest
  follow, not rewritten into something new.
- `frontend/tool/golden_path_check.py` locates those controls by name
  rather than by their place in a bar, and its module docstring loses the
  paragraph explaining why it could not.

# Open Questions

- **Is the tooltip always the right label?** Promoting each existing
  tooltip is the cheap reading and is probably right for every control here,
  but a tooltip is written to be read beside the icon while a label is read
  instead of it. Whoever prepares this should decide whether any control
  wants a fuller label than its tooltip, or settle that they are the same
  string everywhere and say so once.
- **Should anything hold the line?** Nothing fails today when a new icon
  button ships without a label — which is how 29 of them did. Whether that
  is worth a widget test, a lint, or only a line in `frontend/CLAUDE.md` is
  open.

# Evidence

- `frontend/lib/sync/presentation/sync_status_icon.dart:41,49` and
  `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:161` —
  the two controls that do carry a label, and the pattern to follow.
- `grep -rn "tooltip:" lib/ --include="*.dart"` — 31 hits across 12 files;
  `grep -rn "semanticLabel"` — 2.
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:179`
  — the floating action button, with neither a tooltip nor a label.
- A `uiautomator dump` of the note editor taken during `D007`: the app bar's
  two action buttons and all six bottom-bar buttons carry
  `content-desc=""` and `NAF="true"`, while the framework's own back button
  beside them carries `content-desc="Back"`.
- `D007`'s `50-result.md`, "Follow-up" — where this was recorded, and why
  it was left out of that task.
