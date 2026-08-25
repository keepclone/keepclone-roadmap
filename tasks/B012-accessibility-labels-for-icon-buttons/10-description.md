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

The client has 37 `tooltip:` arguments across 14 presentation files. One
of them pairs the tooltip with a `semanticLabel` — `SyncStatusIcon` — and
so do `NoteCard`'s two markers, which are not buttons; all three are
places where the author stopped and thought about it, and carry the same
comment in slightly different words: "a state only a sighted user can
read is not a state the app has reported". The rest were written the
ordinary way and carry no name at all.

So this is not a missing decision. The rule is already in
`frontend/CLAUDE.md` ("use the `Semantics` widget to provide clear,
descriptive labels for UI elements"), and the pattern that satisfies it is
already in the codebase. What is missing is the other 36 applications
of it, and something that fails when the thirty-fifth ships bare.

The controls affected are the ones a user reaches for constantly: pin and
archive in the editor's app bar, the whole editor bottom bar (add, colour,
formatting, undo, redo, more) and its checklist menu, every button on the
markup strip, the notes list's column, sort and account buttons, the
selection app bar's five, the trash card's restore and delete-forever, the
rename/delete/restore controls on the labels screen, and the two in
`auth/presentation/`. The list's floating action button — the control that
creates a note — is a step worse: it has no `tooltip` either, so there is
nothing to promote.

Found while executing `D007`. The on-device check cannot ask for these
controls by name, and locates them by counting along a bar instead; that
workaround can be deleted once this lands, which is a second, smaller
reason to do it.

**Four things were settled in preparation**, none of which the executor
has to decide again:

- **The tooltip is the label, except where the control repeats.** A
  control that appears once on its screen takes its tooltip verbatim. A
  control that appears once per row — rename and the two trashed-label
  actions on the labels screen, restore and delete-forever on a trash
  card, revoke on a device or an API key — names the row it acts on
  instead, because a screen reader hears "Rename" five times with nothing
  saying which label.
- **The floating action button says "New note"**, as both its tooltip and
  its label. It gains a hover tooltip on web and Linux desktop, where it
  had none; that is an intended visible change.
- **The sync icon gains a stable name.** Its label is whatever sync is
  saying at that moment, so the on-device check cannot look it up. It
  keeps that sentence and gains "Sync status" beside it, which is a
  wording refinement to `ADR-0032` §"Colour is never the only carrier"
  rather than a change to what it decided — the sentence is still
  announced, and colour is still not the only carrier.
- **A widget test holds the line.** Nothing mechanical fails today when a
  new icon button ships bare, which is how 36 of them did.

# Goal

Every control a user can act on names itself to a screen reader, so the app
follows the accessibility rule it already documents — and a control added
later that does not, fails a test.

# Acceptance Criteria

- Every icon-only control in `lib/**/presentation/` publishes an
  accessibility label, including the notes list's floating action button,
  which today has no tooltip to derive one from.
- A control whose meaning changes with its state says which state it is in,
  the way the existing tooltips already do — "Pin" against "Unpin",
  "Archive" against "Unarchive".
- A control that appears once per row names the row's subject — the
  label, the note, the device — rather than repeating a bare verb.
- `uiautomator dump` shows a non-empty `content-desc`, and no `NAF` flag, on
  the buttons of the notes list, the editor, the markup strip and the trash.
- The sync icon publishes a name containing `Sync status` as well as the
  sentence it already published, and `ADR-0032` and
  `frontend/doc/architecture/sync-status.md` say so.
- `NoteCard`'s two markers keep the `semanticLabel` shape they already
  have.
- A test in `fvm flutter test` fails when any button on the editor, the
  editor bottom bar, the markup strip, the notes list, the selection app
  bar, the labels screen or a trash card reaches the semantics tree with
  an empty name.
- `frontend/tool/golden_path_check.py` locates every control it now counts
  for — the FAB, pin, formatting, close-formatting, more and the sync icon
  — by name, and its module docstring loses the paragraph explaining why it
  could not, as does the matching paragraph in
  `frontend/doc/architecture/testing.md`.

# Evidence

- `frontend/lib/sync/presentation/sync_status_icon.dart:42,56` and
  `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:466,490`
  — the controls that do carry a label, and the pattern to follow.
- `grep -rn "tooltip:" lib/ --include="*.dart"` — 37 hits across 14 files;
  `grep -rn "semanticLabel"` — 3, in 2 files.
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:338`
  — the floating action button, with neither a tooltip nor a label.
- A `uiautomator dump` of the note editor taken during `D007`: the app bar's
  two action buttons and all six bottom-bar buttons carry
  `content-desc=""` and `NAF="true"`, while the framework's own back button
  beside them carries `content-desc="Back"`.
- `D007`'s `50-result.md`, "Follow-up" — where this was recorded, and why
  it was left out of that task.
