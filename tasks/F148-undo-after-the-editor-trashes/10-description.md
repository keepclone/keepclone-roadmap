# Say "Note moved to trash" with Undo after the editor trashes a note

# Abstract

The editor's more sheet trashes a note after asking (`B106`), then
pops, and the screen it lands on says nothing: no notice, no Undo. The
old client asked the same question and then said "Note moved to trash"
with an Undo over the list (`F049`); Keep offers the same Undo in a
snackbar on the list after the editor's Delete. A batch trash on this
shell's own list already offers Undo; a trash from the editor is the
one that does not.

# Context

```yaml
new shell, at 66398c69:
  mobile/lib/notes/editor/note_editor_screen.dart:
    _trash (799-823): trashWindow -> confirmTrashNotes(count: 1) ->
      _editor.trashIt() -> Navigator.pop()        # nothing said after
    _closeOnceGone (259-271): takes the messenger before the pop and
      says "This note was deleted forever." over what is underneath
  mobile/lib/notes/editor/open_note_editor.dart:
    trashIt (1609): _leaving -> CloseNote, then Trash; a refusal is
      swallowed by _asked, so the screen cannot tell a taken trash
  mobile/lib/notes/list/notes_list_screen.dart:
    _trashSelection (609-640): "N note(s) moved to trash" + Undo
    _say (455-462): removeCurrentSnackBar, persist: false
  mobile/lib/sync/copy_review_screen.dart:
    _sayCopyTrashed (265-279): "Copy moved to trash" + Undo, built from
      the seam and the id alone, said after the pop
  who pushes the editor:
    notes_list_screen.dart:332 (a new note), :371 (a card)
    sync/widgets/row_card.dart:67 ("Open note" on the sync screen)
old client (read-only reference):
  frontend/lib/notes/presentation/note_editor/note_editor_screen.dart
    _trashNote (705-731): asks confirmTrashNote, trashes, pops, then
    the app's messenger shows "Note moved to trash" (persist: false)
    with Undo -> notes.restore(noteId)
```

The undo is a restore, not an unwind: it clears the trash stamp and
syncs like any restore, so it reaches the other devices too. The
core answers `Restore` of a note it no longer holds with `NoSuchNote`
(`core/doc/architecture/application-api.md`), which is what an Undo
pressed after another device deleted the note for good meets. No core
command is missing.

Delete forever from a trashed note's sheet is out of scope: it cannot
be undone, and its dialog says so.

## Widened, and moved to v2.0, on 2026-09-26

Filed in v2.1 at `B106`. `F117`'s execution found the same gap from
the golden path (its `50-result.md`, Findings to file, 1). The old
client had the notice, and its golden path asserted it
(`frontend/tool/golden_path_check.py:111` `TRASH_NOTICE`, `:1028`), so
version 1 keeps it and the port of the golden path takes the check
back: `mobile/tool/golden_path_check.py` `step_delete` (905-952)
confirms "Delete note?" and sees the note leave the list, and checks
no notice and no Undo.

## Settled in preparation (defaults, open to veto)

```yaml
the question stays:
  the old client asked and then offered Undo; the maintainer chose to
  ask in F049, because the note leaves every device and an Undo is
  gone in seconds, and B106 kept Keep's no-question way as a veto not
  taken. The list's batch trash asks too. This task adds the notice
  after the question; it does not remove the question.
the editor says it:
  over the messenger it took before the pop, as _closeOnceGone and the
  copy review already do - so it lands on whatever pushed the editor
  (the list, or the sync screen), and the Undo is built from the core
  and the note id alone, never the disposed screen
the words: "Note moved to trash", action "Undo" - the old client's,
  Keep's, and the old golden path's TRASH_NOTICE
```

# Goal

After the editor trashes a note, the screen the person lands on says
"Note moved to trash" and offers Undo; Undo restores the note on every
device, and an Undo that can no longer restore says why.

# Acceptance Criteria

- Delete in the more sheet, then Delete in the question: the editor
  closes and the screen under it shows "Note moved to trash" with an
  Undo action.
- Undo sends one `Restore` naming the note, after its `Trash`; the
  notice goes.
- Undo on a note deleted forever meanwhile (the fake refuses `Restore`
  with `NoSuchNote`, as the core does) says "This note was deleted
  forever."; any other refusal, or no answer, says a sentence of its
  own. Nothing is said silently wrong.
- Cancel, a tap outside, a window that cannot be read, a note trashed
  elsewhere while it asks, and a `Trash` the core refuses each show no
  notice.
- The notice replaces whatever snackbar is up, and goes by itself
  (`persist: false`).
- Widget tests cover each criterion above, the notice's seen red on
  today's code.
- `mobile/doc/architecture/editor.md`, "The more sheet's Delete asks
  first", says what follows the trash and why the question stays.
- `mobile/tool/golden_path_check.py`'s delete step checks the notice,
  presses Undo, sees the note back on the list, and trashes it again;
  it passes on the emulator against a stack of one's own.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `B106`'s `10-description.md`, "What Keep does, and why this asks
  anyway" and "Out of scope: the Undo after the editor trashes"
- `F049` (done): the old client's ask-then-trash with Undo
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
  `_trashNote`
- `mobile/lib/notes/editor/note_editor_screen.dart` `_trash`,
  `_closeOnceGone`; `mobile/lib/sync/copy_review_screen.dart`
  `_sayCopyTrashed`
- Keep: the editor's Delete closes the note and the list shows "Note
  moved to trash" with Undo, asking nothing
- `F117`'s `50-result.md`, Findings to file, 1
- `frontend/tool/golden_path_check.py:111, 1028`;
  `mobile/tool/golden_path_check.py:905-952` (66398c69)
