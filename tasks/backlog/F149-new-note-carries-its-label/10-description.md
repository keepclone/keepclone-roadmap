# Give a note created in a label's view that label from the start

# Abstract

In Keep, a note created from a label's page carries that label from
the moment it opens: its chip shows on the empty note in the editor.
Left without a word it is still an empty note, and backing out of it
discards it and says so. Here the list's `+` creates a bare note in
every view, so a note written from a label's page is not in that
label and leaves the view the person was looking at.

# Context

## What Keep does

On a label's page, `+` opens a new note that already carries the
label; the chip is drawn under the empty body (the maintainer,
2026-09-24). A label is not content: F006 checked against Keep on
2026-08-13 that "adding a label, pinning or archiving a note does not
make it a note that was written in", and a new note left with no
title and no body is trashed with the snackbar `Empty note
discarded`.

## What the code does today

```yaml
mobile, at e6a87a6:
  notes_list_screen.dart:
    the FAB (768-774): shown in every view but Trash and while
      selecting; onPressed: _writeANewNote
    _writeANewNote (307-327): core.createNote(), then pushes
      NoteEditorScreen(justCreated: true); the view showing
      (_showing, a NotesDestination) is not consulted
  notes_destination.dart: NotesDestination.label(Label) holds
    ViewFilter.label(labelId: label.id); the id is the drawer's Labels
    answer, a survivor
  core_notes.dart: createNote(); addLabel(noteId:, labelId:)
  editor/open_note_editor.dart leave() (233-250): discards when
    justCreated && _shown.isEmpty && _shownTitle.isEmpty, by
    core.trash - labels are not read, so a labelled empty note is
    already discarded
  editor/note_editor_screen.dart _leave (187-201): the snackbar
    'Empty note discarded'
  editor/widgets/note_label_chips.dart: the chips, from the note's
    labels
core, at e6a87a6:
  messages.rs Command::CreateNote: no fields
  application/notes.rs create_note: creates, then closes the note
    ("whether an editor exists is the shell's to decide"); the shell
    sends OpenNote next
  application.rs AddLabel -> set_label -> Account::set_note_label: a
    list command; "None of them needs the note open"
frontend (the old client): createNote() took no label either, so this
  is a gap against Keep and not something the old client shipped;
  its discard said 'Empty note discarded' (notes_list_screen.dart:107)
  and counted title, body and pictures as content, never labels
  (note_content.dart holdsContent)
```

## Decision: the shell attaches the label, no core field

`CreateNote` takes no label. Two shapes put one on:

```yaml
shell_second_command:   chosen
  what: in a label's view, _writeANewNote sends createNote, then
        addLabel(noteId, labelId) for the view's label, then pushes
        the editor
  for:  no message change, so no regeneration and no runs-alone
        slot; the note is closed between the two (create_note closes
        it), so the label is a list write outside any session's undo
        - Undo in the editor never takes the label off; the editor
        opens after both, so its first read draws the chip
  cost: two record writes rather than one; a refusal between them
        leaves a bare note (below)
core_field:             not taken
  what: CreateNote { label_id: Option<String> }, set in the same
        LoroDocument before its one commit
  for:  one write, atomic
  cost: a message change (the runs-alone slot, bindings regenerated,
        the golden-path fixture), for an atomicity nothing here needs:
        a bare new note is what the person had before this task
```

## Open to veto

- **The label is refused between the two commands** (the label was
  trashed or merged on another device a moment before, the account is
  full, signed out): the editor still opens on the bare note, and the
  list says the label could not be put on it, in the wording its
  label sheet uses for the same refusal. The alternative is to trash
  the new note and open nothing.
- Only a label's view attaches anything. Notes and Archive create a
  bare note as today (what `+` does in Archive is not this task's).

## Placement

After `B102`, which makes a label's view hold every note carrying the
label: the note written here lands in the view it was written from,
and `B102`'s sections are what it lands in. Before `F117`.

# Goal

A note created from a label's view carries that label from the start,
its chip shows in the editor on the empty note, and closing it still
empty discards it with `Empty note discarded`.

# Acceptance Criteria

- In a label's view, `+` opens the editor on a new note that carries
  the view's label; the editor draws its chip before anything is
  typed.
- Backing out of that note with no title and no body trashes it and
  shows `Empty note discarded`, as a bare new note does; the label
  does not make it content.
- A note written in and closed stays, carries the label, and is in
  the label's view on return.
- Undo in the editor never takes the label off.
- In Notes and Archive, `+` creates a bare note as before.
- A refused `addLabel` opens the editor on the bare note and the list
  says the label could not be put on (open to veto above).
- Widget tests over the fake core drive the FAB in a label's view
  (the label is sent after the create and before the editor opens;
  the chip shows; back on the empty note discards with the snackbar)
  and in Notes (no label sent); each is seen red first.
- `mobile/doc/architecture/notes-list.md` says what `+` does in a
  label's view, and why the label goes in a second command.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- The maintainer, 2026-09-24: Keep gives a note created on a label's
  page that label, chip shown on the empty note, and discards it when
  closed empty
- `F006` (archive): Keep checked on 2026-08-13; labels, pin and
  archive are not content; `Empty note discarded`
- `mobile/lib/notes/list/notes_list_screen.dart` `_writeANewNote`, the
  FAB; `notes_destination.dart`
- `mobile/lib/notes/editor/open_note_editor.dart` `leave`;
  `note_editor_screen.dart` `_leave`
- `core/crates/keepclone-core/src/application/messages.rs`
  `Command::CreateNote`; `application/notes.rs` `create_note`,
  `set_label`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:107`,
  `frontend/lib/notes/domain/note_content.dart` `holdsContent`
