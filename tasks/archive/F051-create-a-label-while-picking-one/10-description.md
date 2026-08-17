# Create a label from the note's label picker, and land in it from the drawer

# Abstract

Labelling a note offers only labels that exist, and "Create new label" opens
a page that creates nothing

# Context

`LabelsScreen` serves two visits: `LabelsMode.edit` from the drawer, and
`LabelsMode.select` from the editor (`labels_screen.dart:30-51`). The create
row is built only in edit mode — `if (!selecting) _CreateLabelRow(...)`
(`labels_screen.dart:231`) — so a user labelling a note can tick existing
labels and nothing else. Typing a name that does not exist filters the list
to nothing and offers no way out.

The editor already has the right behaviour one screen over. The `#` picker
inside the note body offers a create row driven by
`LabelIndex.nameToCreate`, which returns the typed name unless an active
label already answers to it (`label_index.dart:130-145`), and
`InlineLabelPicker` renders it first with the note that it must not move as
matches come and go (`inline_label_picker.dart:14-58`). The rule exists; the
select screen does not use it.

The drawer's two entry points into edit mode are also indistinguishable
today. **Create new label** (`app_drawer.dart:70-80`) and the **Edit** button
in the labels header (`app_drawer.dart:137-151`) both push
`LabelsScreen.edit()` and land on the same idle page — so the entry that
says "create" creates nothing until the user finds the row and taps it.

`_CreateLabelRow` already has both states, idle and creating
(`labels_screen.dart:303-350`), and `_creating` is driven off the focus node
(`labels_screen.dart:75-79`), so what is missing is who asks for that focus
and when.

Requested wording, translated from the German the user gave: the row reads
`+ Create "example"`.

# Goal

A label can be created from the note's label picker, and the drawer's create
entry lands in a focused create row.

# Decisions

**The drawer's two entries become a third named constructor,
`LabelsScreen.create()`, not an argument to `LabelsScreen.edit()`.** The
screen already derives its fields from which constructor was used, so this
is the shape it is in rather than a new one, and the call sites read as
intents — `.edit()`, `.select()`, `.create()` — instead of an option flag a
reader has to decode. `LabelsMode` stays at two values: what changes
between the drawer's entries is the initial focus, not what the page is
for, and a third mode would force every switch over it to handle a case
that changes nothing.

**In select mode the create row takes its text from the app-bar filter, not
from a second controller.** The typed name lives in one place, so there is
no state where two fields hold different answers to the same question. The
row is therefore a tap row — `+ Create "<name>"`, the same one
`InlineLabelPicker` renders — and not a field.

**The app-bar filter is shown only when there is something to filter.** A
search box over an empty list is dead UI, and hiding it is what makes "one
text field on screen" structural rather than a matter of care: the filter
exists exactly when the account has active labels, and the create row is a
field exactly when it does not.

**That filter does not take the focus when the page opens.** The picker is
reached to tick a label far more often than to type one, so a keyboard on
arrival covers the list the user came for. It is the create row that opens
focused, and only where there is nothing to tick.

**Waking the create row moves nothing.** Cancel renders exactly where the
plus was and create at the row's right edge, rather than each being inset
by the padding and the 48-pixel tap box a button carries; what the user
sees change is then the change that happened.

# Acceptance Criteria

Select mode, opened from the note editor:

- Typing a name that no active label answers to shows a create row reading
  `Create "<typed name>"`, with a leading `+`.
- The row is not shown when the typed name matches an existing active label,
  the same rule `LabelIndex.nameToCreate` already applies to the `#` picker.
- Choosing it creates the label and puts it on the note being labelled, so
  the user does not have to then find and tick it.
- With an empty search field and no labels in the account at all, the create
  row is shown in edit mode with its field focused, so the user can type
  straight away — and the app bar shows a title rather than a search field,
  so that focused field is the only one on screen.
- With an empty search field and labels present, no create row is shown.
- Opening the page focuses nothing and raises no keyboard: the search field
  is there to be tapped, not to be typed into on arrival.

The create row:

- Waking it moves neither icon nor field: cancel takes the plus's position,
  and create sits at the row's right edge.
- While it is being typed in, the field is ruled off above and below — one
  pixel, the hint's colour, the full width of the screen.

Drawer:

- **Create new label** opens the labels page with the create row in edit mode
  and its field focused.
- **Edit** opens the same page idle: no create row in edit mode, nothing
  focused, no keyboard.

Both:

- Creating a name an existing label answers to reuses that label rather than
  minting a second one — including a *trashed* label, which
  `LabelService.idForName` restores (`label_index.dart:130-142`).
- The duplicate-name snackbar path (`labels_screen.dart:118-120`) still
  applies where it can still be reached.
- Covered by widget tests: one per entry case above.

# Evidence

- User report, 2026-08-15, with all four entry cases spelled out
- User review of the built screen, 2026-08-15: the icons shifting as the
  create row wakes, the missing rules around its field, and the keyboard
  arriving over the picker
- `frontend/lib/notes/presentation/labels/labels_screen.dart:231` — the
  create row built only when not selecting
- `frontend/lib/notes/presentation/labels/labels_screen.dart:210-221` — the
  app-bar filter field that is the select mode's search
- `frontend/lib/notes/domain/label_index.dart:130-145` — `nameToCreate`, the
  rule this screen should be using
- `frontend/lib/notes/presentation/note_editor/widgets/inline_label_picker.dart:14-58`
  — the `#` picker that already behaves this way
- `frontend/lib/notes/presentation/notes_list/widgets/app_drawer.dart:70-80,137-151`
  — the two entries that push the identical route
- `frontend/lib/notes/domain/label_service.dart:75-83` — `idForName`, which
  is what makes a typed name reuse an id rather than mint one
- `frontend/lib/notes/domain/note_service.dart:236-242` — `addLabel`, the
  transactional write that puts the id on the note
