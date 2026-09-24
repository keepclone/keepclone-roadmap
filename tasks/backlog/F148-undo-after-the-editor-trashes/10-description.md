# Offer Undo on the list after the editor trashes a note

# Abstract

The editor's more sheet trashes a note after asking (`B106`), then
pops, and the list it lands on says nothing: no notice, no Undo. The
old client said "Note moved to trash" with an Undo, over the list
(`F049`), and Keep offers Undo in a snackbar on the list after the
editor's Delete. A batch trash on this shell's own list already offers
Undo; a trash from the editor is the one that does not.

# Context

```yaml
new shell, at 6718c10:
  mobile/lib/notes/editor/note_editor_screen.dart:
    _trash (688-706): trashWindow -> confirmTrashNotes(count: 1) ->
      _editor.trashIt() -> Navigator.pop()        # nothing said after
  mobile/lib/notes/list/notes_list_screen.dart:
    _pushAndDrainOnReturn (262-268): push<void>, nothing read back
    _trashSelection (563-590): trash, then
      _offerUndo('N moved to trash', restore)      # the list's Undo
    _say: SnackBar(persist: false), removeCurrentSnackBar first
  who pushes the editor:
    notes_list_screen.dart:311 (a new note), :330 (a card)
    sync/widgets/set_aside_card.dart:252 (a note set aside by sync)
old client (read-only reference):
  frontend/lib/notes/presentation/note_editor/note_editor_screen.dart
    _trashNote (705-731): trash, pop, then the app's messenger shows
    "Note moved to trash" with Undo -> notes.restore(noteId); the
    messenger is read before the await so the notice outlives the pop
```

The undo is a restore, not an unwind: it clears the trash stamp and
syncs like any restore, so it reaches the other devices too. The
note's session is already closed by `trashIt` (the "session is closed
by leaving" trap in `mobile/doc/architecture/editor.md`), so the
restore is the list's `core.restore`, as `_trashSelection`'s undo is.

Delete forever from a trashed note's sheet is out of scope: it cannot
be undone, and its dialog says so.

## Open question: how the list learns the editor trashed

```yaml
A_editor_answers_its_outcome:   # default, open to veto
  what:  the editor pops with a result saying it trashed the note;
         the list's push reads it and calls _offerUndo with the same
         sentence shape and restore as a batch of one
  for:   the list owns every Undo it shows, with its own _say rules
         (persist: false, one snackbar at a time); one sentence for
         one trash wherever it started
  cost:  _pushAndDrainOnReturn stops being push<void> for the editor;
         set_aside_card's push has to decide whether it offers Undo
         too (it sits on the sync screen, not the list)
B_editor_shows_it:              # the old client's way
  what:  the editor reads the app's ScaffoldMessenger before trashing
         and shows the notice itself after the pop
  for:   one place, whoever pushed the editor; exactly the old client
  cost:  the editor calls restore after its own session is gone, and
         a second copy of the list's snackbar rules
```

# Goal

After the editor trashes a note, the screen the person lands on says
the note moved to the trash and offers Undo; Undo restores the note on
every device.

# Acceptance Criteria

- Trashing from the editor's more sheet and confirming lands on the
  list with "Note moved to trash" (preparation settles the exact
  words against the list's batch sentence) and an Undo action.
- Undo restores the note: it is back in the list, not in Trash, and the
  restore is sent like any other (a widget test over the fake core
  sees the `Restore` command).
- Declining the question, or a note trashed elsewhere while it asks
  (`B106`), shows nothing.
- The snackbar does not persist past a route pushed over the list
  (`persist: false`, as `_say` already does).
- Widget tests cover the first three criteria, seen red on today's
  code.
- `mobile/doc/architecture/editor.md` (the more sheet's Delete) says
  what follows the trash, and why.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `B106`'s `10-description.md`, "Out of scope: the Undo after the
  editor trashes", and its `50-result.md`, Follow-up
- `F049` (done): the old client's ask-then-trash with Undo
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
  `_trashNote`
- `mobile/lib/notes/editor/note_editor_screen.dart` `_trash`;
  `mobile/lib/notes/list/notes_list_screen.dart` `_trashSelection`,
  `_offerUndo`, `_pushAndDrainOnReturn`
- Keep: the editor's Delete closes the note and the list offers Undo
  in a snackbar (`B106`'s description)
