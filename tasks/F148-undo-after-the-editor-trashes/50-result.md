# Result: F148

## Commit

On `feat/F148-undo-after-the-editor-trashes`, 94c484e2, one commit on
66398c69:

```text
feat(editor): offer undo after the editor trashes a note

The editor's Delete asked, trashed and popped, and the screen beneath
said nothing: the one trash in the shell with no way back from where
the person lands. The old client and Keep both say "Note moved to
trash" with Undo there.

The question stays; after a trash the core took and a pop the editor
made, it says the notice over the messenger it took first, so it
lands on the list or the sync screen. Undo is a Restore built from
the core and the id alone, and says why when the note was deleted
forever, refused, or the core did not answer. The golden path presses
Undo, sees the note back, and trashes it again.

Closes F148
```

## Summary

After the more sheet's Delete and the question's Delete, the editor
pops and the screen beneath (the list, or the sync screen from "Open
note") shows "Note moved to trash" with Undo. Undo sends one `Restore`
naming the note. The question before it is unchanged (F049, B106).
Nothing follows a refused Trash, Cancel, a tap outside, a window that
cannot be read, a note trashed elsewhere while it asks, or a gone
close that popped first.

```yaml
Undo -> Restore:
  Done:                nothing more said; the note is back
  NoSuchNote:          "This note was deleted forever."
  other refusal:       "That note could not be restored. Try again."
  no answer (a throw): "The app could not reach its own core. Try again."
dismissal: removeCurrentSnackBar first, persist: false, the action's
  press hides it
```

## Changes

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  _trash takes the messenger before its first await, reads trashIt's
  answer, pops, and says the notice only after a taken trash and its
  own pop. Two static methods beside it, _sayMovedToTrash and
  _undoTheTrash, build the notice and run the Undo from the core and
  the id; static, so they cannot reach the disposed state
mobile/lib/notes/editor/open_note_editor.dart:
  _asked answers whether the core took the call; _leaving and trashIt
  pass it on (Future<bool>). deleteForever and _closeSession keep
  their shapes
mobile/lib/notes/editor/widgets/confirm_trash.dart:
  its doc comment names both undos (list and editor)
mobile/test/notes/editor/note_editor_screen_test.dart:
  new group "the screen beneath says the trash, and offers Undo" (8
  tests); the four B106 tests gain "no notice"; _Note gains
  refusesTrash, refusesRestore and deletedForever()
mobile/doc/architecture/editor.md:
  "The more sheet's Delete asks first": the notice, its Undo, why the
  question stays, and the outcome table
mobile/tool/golden_path_check.py:
  TRASH_NOTICE and UNDO; step_delete deletes, checks the notice and
  Undo, presses Undo from the tree that saw it, sees the note back,
  and deletes again with the notice seen; the notice is polled with
  dumps back to back; the docstring's walk names the undo
doc/toolbox.md:
  the golden path row's "trash it" names the undo
```

## Tests

```yaml
dart format --set-exit-if-changed: clean
flutter analyze: No issues found
flutter test: 1616 passed (base 1608; +8)
note_editor_screen_test.dart: 83 passed (base 75)
red at the base: 7 new tests (every one claiming the notice); the
  Trash-refused test and the B106 "no notice" claims were green there
grep "Note moved to trash" note_editor_screen.dart: one line (851)
grep -rn "Note moved to trash" mobile/lib/notes/list/: nothing
grep TRASH_NOTICE golden_path_check.py: constant (114) and its uses
cairn arch check: no error (10 core notices, unchanged)
```

Golden path, emulator-5554, against a stack of its own
(keepclone-f148, backend :8148, torn down with -v after), the
committed script:

```text
== Opening the note again
== Deleting it to the trash
   [ok] the note left the notes list, and the list offers Undo
== Taking it back with the notice's Undo
   [ok] Undo put the note back on the list
== Opening the note once more
== Deleting it to the trash
   [ok] the note left the notes list, and the list offers Undo
== Looking for it in the trash
   [ok] the note is in the trash
== Reading the note index the trash's walk filled
== Syncing from the sync screen
   [ok] sync screen says 'Everything is synced'
== Reading the core's sync tables
   [ok] outbox empty, nothing due, the note delivered, records
        {'labels': 1, 'note': 1, 'settings': 1}, cursor at 13
   [ok] the delete synced: the note's delivered version moved
GOLDEN PATH: ALL CHECKS PASSED
```

Every earlier step passed as well (enrol through the first sync).
Passing needed a host load below ~6: at 12-18 the runs failed before
the delete step (log, "Dead ends").

Emulator after: the screenshots APK (keepclone-26eabe0-debug.apk)
reinstalled, the app's data cleared (signed out, as it was found),
`adb reverse tcp:8080 tcp:8080` restored, the lock released.

## Emulator step for the next APK batch

1. Open a note, More, Delete, Delete: the list shows "Note moved to
   trash" with Undo.
2. Press Undo: the note is back on the list, not in Trash, and the
   notice is gone.
3. The same again, pressing nothing: the notice goes by itself within
   seconds.
4. Sync screen, "Open note" on a set-aside card, More, Delete, Delete:
   the notice shows over the sync screen.
5. A second device deletes the note forever from its trash and syncs;
   press Undo on the first: "This note was deleted forever."

## Documentation

`mobile/doc/architecture/editor.md` (the Delete section) and the
toolbox's golden path row. The list's words ("1 note moved to trash")
and every file under mobile/lib/notes/list and mobile/lib/sync are
unchanged.

## Findings to file

1. The golden path is not robust on a loaded host. At host load 12-18
   the emulator ANRs, the core fails to start with
   `secureStoreUnavailable` ("the keystore did not answer"), the first
   taps on the connect screen are swallowed so the address is never
   typed, and `_type_into_field` doubles or drops characters. The
   script reports these as "the server never answered" or "the field
   would not take", which points away from the cause. It could check
   the load, or say when the core did not start.
2. The shell answers a keystore that does not reply in time with a
   dead start screen ("the core did not start: ...") and an ANR, with
   no Try again. On a slow phone that may be what a person meets.
   Worth a look at whether the keystore read blocks the UI thread.

## Follow-up

None beyond the findings.
