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

## Widened, and moved to v2.0, on 2026-09-26

Filed in v2.1 at `B106`. `F117`'s execution found the same gap from
the golden path (its `50-result.md`, Findings to file, 1: "the list
shows no 'Note moved to trash' with Undo. Keep shows exactly that, and
`frontend/` did (its golden path asserted it)"). The old client had
the notice, so version 1 keeps it: the task moves to v2.0, and the
port of the golden path takes back the check the old one made.

```yaml
at 0607bb0f:
  mobile/lib/notes/editor/note_editor_screen.dart:799-823 _trash:
    unchanged in shape - confirm, trashIt(), Navigator.pop(), nothing
    said after
  frontend/tool/golden_path_check.py:111 TRASH_NOTICE = "Note moved to
    trash"; :1028 ok("the note was moved to the trash, with an undo
    offered")
on F117's branch (845a04b4):
  mobile/tool/golden_path_check.py:906-952 the delete step: confirms
    "Delete note?" and checks the note left the list; no notice, no
    Undo checked
```

`F117` is a dependency only because the golden path this task extends
lands with it.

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
- `mobile/tool/golden_path_check.py`'s delete step checks the notice
  and its Undo, as the old client's golden path did, and passes on the
  emulator.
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
- `F117`'s `50-result.md`, Findings to file, 1
- `frontend/tool/golden_path_check.py:111, 1028` (0607bb0f);
  `mobile/tool/golden_path_check.py:906-952` (845a04b4)
