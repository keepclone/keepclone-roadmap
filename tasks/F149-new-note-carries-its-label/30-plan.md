# F149 — plan

Against main `1e2fb38`. Depends on `B102` (executing on its own
branch); the seams it leaves are under **Against B102**.

## Analysis

Ranked by what the change rests on.

```yaml
1 mobile/lib/notes/list/notes_list_screen.dart:
  _writeANewNote (307-327): createNote(); CoreRefused -> _sayWhyNot
    ('That note could not be made. Try again.' + signed-out/full);
    other throw -> _coreIsGone; then _pushAndDrainOnReturn(
    NoteEditorScreen(justCreated: true)). _showing is not read.
  FAB (768-774): every view but Trash, not while selecting.
  _say (423-430): the one snackbar path; persist: false.
  constants (856-861): _coreIsGone, _signedOut, _accountFull - the
    same strings label_sheet_actions.dart keeps privately (160-165).
  _covered / pausedDuring (287-299; open_notes_view.dart 234-244):
    the view is paused only while the editor route is up.
2 mobile/lib/notes/list/notes_destination.dart:
  NotesDestination.label(label) holds ViewFilter.label(labelId:
    label.id) (19-20); isArchive/isTrash are the only getters on the
    filter. No getter answers "which label" yet.
```

Answers to the lead's three checks:

```yaml
undo_sees_the_label: never, if and only if AddLabel precedes OpenNote.
  - an open note's list write IS an undo step: core
    tests/application_editor.rs:1793 pinning_an_open_note_is_an_undo_step
    (apply_to_note goes through the session, account/notes.rs:811-815)
  - CreateNote closes the note (application/notes.rs:33); on a closed
    note apply_to_note writes the stored record (account/notes.rs:
    816-821); OpenNote builds a new Session (account/notes.rs:290-296,
    539-547) and close_note drops the stack (298-300)
  - so the order test (T1) is what carries AC "Undo never takes the
    label off"; the fake cannot model undo
justCreated_discard_reads_labels: no.
  open_note_editor.dart:244 discarding = justCreated && _shown.isEmpty
  && _shownTitle.isEmpty; `labels` (178) is read only by the chips.
  leave() is not touched by this task.
label_view_shows_the_note_on_return: yes, but not by NoteChanged.
  The list follows ViewChanged for its own view id only
  (open_notes_view.dart:273-279). AddLabel moves the account
  (application.rs:709) and the core reprojects the label view; the
  change arrives before the push (view not yet paused) or is unioned
  while paused and drained on return (resume, 221-226). A discard's
  Trash drains the same way, so the card leaves again.
```

Other facts the plan uses:

- The chip strip is `NoteLabelChips(labels: _editor.labels)`
  (note_editor_screen.dart:538), names from the first `Note` read after
  `OpenNote` (open_note_editor.dart:216-217): a label written before
  the push is drawn on the first frame with a note.
- A refusal is nearly unreachable: `set_note_label` refuses no unknown
  id, writes a trashed or aliased one, answers a purged one `Done`
  without writing (account/notes.rs:596-615, labels.rs:160-166).
  Signed-out and full would normally refuse `CreateNote` first. What
  remains is a state change in the gap and a core that throws.
- A trashed label's view is left for Notes by `_readLabels` on
  `LabelsChanged`; the destination showing at the tap is therefore a
  live label or one about to be left. Either way the id is sent.
- The label sheet says a one-note refusal as `1 note could not be
  labelled. Try again.` (label_sheet_actions.dart:124-138), with the
  signed-out and full sentences before it, `_coreIsGone` on a throw.
- Existing test notes_list_screen_test.dart:823 taps `+` in `Work`;
  its fake answers `AddLabel` with `Done` and stays green.

## Implementation strategy

```yaml
chosen: the shell's second command, awaited, before the push
  NotesDestination: `String? get labelId` - the filter's label id,
    null for Notes, Archive, Trash. A getter beside isArchive/isTrash,
    never a comparison of names.
  _writeANewNote:
    labelId read from _showing at the tap, before createNote
    createNote as today (refusal and throw unchanged)
    if labelId != null: await _labelTheNewNote(noteId, labelId)
    push the editor as today
  _labelTheNewNote: addLabel; CoreRefused -> _say(sentence for the
    failure); other throw -> _say(_coreIsGone); never returns early:
    the editor opens either way
  sentence: Failure_SignedOut -> _signedOut, Failure_AccountFull ->
    _accountFull, else '1 note could not be labelled. Try again.'
  said before the push: the snackbar crosses to the editor route,
    where the person is looking
rejected:
  core_field: CreateNote { label_id } - settled in 10-description.md
  editor_attaches: NoteEditorScreen(labelId:) sending AddLabel after
    OpenNote - an undo step (analysis), and the editor learning
    which view pushed it
  unawaited_label: fire AddLabel and push at once - races OpenNote,
    so the chip and the undo stack depend on scheduling
  trash_on_refusal: the veto alternative, below
```

## Files to modify

- `mobile/lib/notes/list/notes_destination.dart` — `labelId` getter.
- `mobile/lib/notes/list/notes_list_screen.dart` — `_writeANewNote`,
  one helper, one sentence function; the new-note doc comment.
- `mobile/test/notes/list/notes_list_new_note_test.dart` — new; the
  tests below with an in-file stateful fake.
- `mobile/doc/architecture/notes-list.md` — "One screen, several
  destinations": what `+` does per destination, and a trap
  `### A new note's label goes on before its editor opens` binding
  `mobile/lib/notes/list/notes_list_screen.dart`.

## The widget tests

Over `FakeCoreClient(answering:)` from `test/support/`; the fake's
state is the test file's, as `notes_list_back_test.dart`'s `_Keep`
does it. What the fake keeps and answers:

```yaml
Settings, Labels: [Label(id: l-work, name: Work)], TrashWindow
OpenView(filter) -> view-N, remembered; ViewCount/ViewWindow by the
  filter over its notes (made-1 admitted under Label(l-work) once
  labelled and not trashed)
CreateNote -> noteCreated(made-1)
AddLabel(made-1, l-work) -> records it, or refuses when told to
Note(made-1) -> noteRead(noteSaying(body, labels: ['Work'] once
  labelled)) - the chip reads what the fake answers, so the fake
  answers the label only after AddLabel was received
Edit -> Reply.edited(...) as note_editor_screen_test.dart:1186 does
Trash(made-1) -> marks it trashed; everything else Done
```

The order assertion reads `core.commands` (every command, in order,
fake_core_client.dart:40-41): the index of
`Command.addLabel(noteId: 'made-1', labelId: 'l-work')` is after
`Command.createNote()`'s and before the first
`Command.openNote(noteId: 'made-1')`'s (freezed equality).

| # | Claim | Red on main? | Mutation a reviewer repeats |
|---|---|---|---|
| T1 | In a label's view, `+` sends CreateNote, AddLabel(new id, view's label), OpenNote(new id), in that order | yes | move the `await` of the label after the push, or delete it |
| T2 | The editor draws the `Work` chip on the empty note before a key is pressed | yes | label after the push (chip never drawn) |
| T3 | Back on that empty note sends Trash(made-1) and shows `Empty note discarded` | no - holds on main | make `leave()` keep a note carrying labels |
| T4 | A note written in (a title typed) and left stays: no Trash, and its card is in the label's view on return | yes | drop the AddLabel (card absent) |
| T5 | In Notes and in Archive, `+` sends no AddLabel | no - holds on main | send the label whenever one is known, e.g. from the last label view |
| T6 | AddLabel refused: OpenNote is still sent and `1 note could not be labelled. Try again.` shows | yes | return before the push on a refusal; or drop the `_say` |

T5's mutation needs a label view visited first, then Notes: the test
goes to `Work` and back before pressing `+`.

## Task checklist

1. Baseline: the done gate below, green, before any edit.
2. Write T1-T6; see T1, T2, T4, T6 red on main; see T3 and T5 red
   under their mutations, then revert the mutation.
3. `labelId` on `NotesDestination`; the shell change.
4. T1-T6 green; each mutation in the table turns its test red.
5. `notes-list.md`: the paragraph and the trap.
6. The done gate.

## Boundaries

- **No core, binding or fixture change**: no field on `CreateNote`,
  nothing under `core/`, `mobile/packages/`, the golden-path fixture.
- **`mobile/lib/notes/editor/` is not touched.** `leave()` and its
  discard rule stay as they are (labels are not content; F006), and
  B120 (a picture is content) owns the next change there. The editor
  gains no parameter naming a label or a view.
- **`test/support/fake_core_client.dart` is not changed**: the state
  lives in the new test file.
- **Only a label's view attaches.** Notes, Archive and Trash behave as
  today; what `+` does in Archive is not this task's.
- **`_sayWhyNot` and the CreateNote path keep their sentences**; the
  new sentence function is separate, not a new arm in it.
- **Do not read or compare the label's name** anywhere in this change;
  the id from the filter is the whole input.
- **No guard against a double tap on `+`** (see Findings); it is not
  this task's.
- frontend/ is read only.

## Definition of done

```sh
cd mobile && fvm dart format .           # leaves no file changed
cd mobile && fvm flutter analyze         # No issues found!
cd mobile && fvm flutter test            # all green
cairn arch check                         # clean
grep -n "labelId" mobile/lib/notes/list/notes_destination.dart
                                         # the getter
grep -n "addLabel\|could not be labelled" mobile/lib/notes/list/notes_list_screen.dart
                                         # the new-note path only
git diff --stat main -- core mobile/packages mobile/lib/notes/editor mobile/test/support frontend
                                         # prints nothing
grep -n "before its editor opens" mobile/doc/architecture/notes-list.md
                                         # the trap heading
```

## Against B102

B102's plan touches, in `notes_list_screen.dart`, `_NotesScrollView`
(three slices), `_selectionBar` (`inArchive` becomes two offers) and
`_archiveSelection`; plus `open_notes_view.dart`, `selection.dart`,
`selection_app_bar.dart`, and every test `Card(`/`Counted` gains
`archived:`/`archivedCount:`. It names neither `_writeANewNote`, the
FAB block, `_say`, the constants nor `notes_destination.dart`. After
B102 lands, re-read:

- `notes_list_screen.dart`: the FAB block in `_scaffold` and the
  constants at the file's end (line numbers move); confirm
  `_writeANewNote` is byte-identical to 1e2fb38's.
- `notes_destination.dart`: that no getter over the filter was added
  that `labelId` duplicates.
- The new test's fake: every `Card(` takes `archived: false` and
  `Counted` takes `archivedCount: 0`, as B102's fake does.
- `notes-list.md`: B102 edits the sections and the batch bar (its
  lines 309, 343, 484-511); the paragraph here goes in "One screen,
  several destinations", which B102 does not name.
- Where the note lands: live and unpinned, so in `Others`, which B102
  draws headless unless `Pinned` or `Archive` is also drawn (its D2).
  T4 finds the card, not a heading.

## Risks

- **T2 proves the fake if the fake answers the label unasked**; it
  answers it only after AddLabel, and T1 alone is the order claim.
- **Snackbar lost across the push.** Said before the push, it has to
  be on the editor's route when T6 looks; if the editor's scaffold
  removes it, T6 goes red and the veto table's alternative (say it on
  return) is the fallback, recorded in the log.
- **The destination moving during CreateNote** (a label trashed
  elsewhere): the id captured at the tap is still sent; the core writes
  a trashed id and the view goes home on `LabelsChanged`. Accepted.

## Open to veto

The lead takes these defaults; the maintainer vetoes from here.

| # | Default | Alternative |
|---|---|---|
| V1 | A refused label still opens the editor on the bare note | Trash the new note and open nothing |
| V2 | Sentence: the sheet's `1 note could not be labelled. Try again.`, with its signed-out and full sentences, `_coreIsGone` on a throw | The list's shape: `That note could not be labelled. Try again.` |
| V3 | Said before the push, so it shows over the editor | Said on return to the list |
| V4 | The label is the destination at the tap | Re-read `_showing` after CreateNote answers |
| V5 | No core test: the session semantics are pinned by `pinning_an_open_note_is_an_undo_step` and the fresh `Session` per open; T1 carries the AC | Add one core test, "a label put on a closed note is not undone once it is opened", making the task `core` too |
| V6 | Tests in a new `notes_list_new_note_test.dart` | In `notes_list_screen_test.dart` (938 lines) beside the existing `+` test |
| V7 | A trap block for the order in `notes-list.md` | A paragraph only |
