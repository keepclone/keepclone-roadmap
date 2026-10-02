# Result: F148

## Commit

On `feat/F148-undo-after-the-editor-trashes`, 2f34edc0, one commit on
77dfd0f6:

```text
feat(editor): offer undo after the editor trashes a note

The editor's Delete asked, trashed and popped, and the screen beneath
said nothing: the one trash in the shell with no way back from where
the person lands. The old client and Keep both say "Note moved to
trash" with Undo there. A back press while the Trash was out also
popped the screen beneath along with the editor.

The question stays; after a trash the core took, the editor says the
notice over the messenger it took first, so it lands on the list or
the sync screen, and it pops only while its route is still current.
Undo is a Restore built from the core and the id alone, and says why
when the note was deleted forever, refused, or the core did not
answer. The golden path presses Undo, sees the note back, and trashes
it again.

Closes F148
```

## Summary

After the more sheet's Delete and the question's Delete, the editor
pops and the screen beneath (the list, or the sync screen from "Open
note") shows "Note moved to trash" with Undo. Undo sends one `Restore`
naming the note. The question before it is unchanged (F049, B106).
Nothing follows a refused Trash, Cancel, a tap outside, a window that
cannot be read, a note trashed elsewhere while it asks, or a gone
close. The editor pops only while its route is still the current one:
a back press while the Trash is out closes the editor once, and the
notice still follows the taken trash.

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
  _trash takes the messenger, the navigator and its route before its
  first await, reads trashIt's answer, pops only while the route is
  current, and says the notice after a taken trash unless a gone
  close started. Two static methods beside it, _sayMovedToTrash and
  _undoTheTrash, build the notice and run the Undo from the core and
  the id; static, so they cannot reach the disposed state
mobile/lib/notes/editor/open_note_editor.dart:
  _asked answers whether the core took the call; _leaving and trashIt
  pass it on (Future<bool>). deleteForever and _closeSession keep
  their shapes
mobile/lib/notes/editor/widgets/confirm_trash.dart:
  its doc comment names both undos (list and editor)
mobile/test/notes/editor/note_editor_screen_test.dart:
  new group "the screen beneath says the trash, and offers Undo" (9
  tests, the back-while-the-Trash-is-out one included); the four B106
  tests gain "no notice"; _Note gains refusesTrash, refusesRestore and
  deletedForever(); _Gate can hold the Trash; _pumpPushed takes an
  optional core
mobile/doc/architecture/editor.md:
  "The more sheet's Delete asks first": the notice, its Undo, why the
  question stays, and the outcome table (a back press while the Trash
  is out included); the gone-close paragraph says _trash pops only
  while its route is current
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
flutter test: 1624 passed at 2f34edc0 on 77dfd0f6 (round 1: 1616 on
  66398c69, base 1608)
red at 66398c69: 7 new tests (every one claiming the notice); the
  Trash-refused test and the B106 "no notice" claims were green there
red at 94c484e2 (round 1's tip): "back pressed while the Trash is out
  closes the editor once, and the notice still shows over the screen
  beneath" - 'Found 0 widgets with text "write a note"', the host
  route popped along with the editor
grep "Note moved to trash" note_editor_screen.dart: one line (860)
grep -rn "Note moved to trash" mobile/lib/notes/list/: nothing
grep TRASH_NOTICE golden_path_check.py: constant (114) and its uses
cairn arch check: no error (10 core notices, unchanged)
```

Golden path, emulator-5554, against a stack of its own
(keepclone-f148, backend :8148, torn down with -v after), round 1's
script, which is unchanged since; not re-run for round 2's `_trash`
fix:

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
3. From review: an Undo refused with `SignedOut` says "That note could
   not be restored. Try again.", which is not something the person
   can do.
4. From review: a Trash from the more sheet while a picture's attach
   is in flight (not yet finishing) closes the session under the
   attach, and whatever the attach then says may replace the notice.
5. From review: the editor test fake's `Restore` arm answers Done for
   any id, so a Restore that named the wrong note would pass; the
   "Undo sends one Restore naming the note" test checks the id
   instead.
6. Following from round 2's rule: a sign-out that pops every route
   while the Trash is out is now followed by the notice, over the
   connect screen, where its Undo meets a signed-out core. The plan's
   last Risk said no notice would land there.

## Follow-up

None beyond the findings.

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
devices: emulator-5554 (steps 1-4); for step 5 the Galaxy S23 (SwiftKey) with the emulator as the second device
frames:  {keepclone}/screenshots/dcb097b
```

- **Step 1, More, Delete, Delete: PASS.** "Note moved to trash" with
  Undo on the list. Frame: `F148-1-notice.png`.
- **Step 2, Undo: PASS.** The note back on the list, not in Trash, and
  the notice gone. Frames: `F148-2-undone.png`, `F148-2-trash.png`.
- **Step 3, pressing nothing: PASS.** The notice gone by itself within
  about 4 s. Frame: `F148-3-notice.png`.
- **Step 4, from the sync screen: PASS.** No set-aside record could be
  made, so *Open note* on a *Pictures waiting to go out* card was used,
  which opens the same editor route. The notice shows over the sync
  screen. Frame: `F148-4-notice-over-sync-screen.png`.
- **Step 5, deleted forever elsewhere, then Undo: NOT SHOWN.** As
  written it cannot fit inside the notice's 4 s (Flutter's default,
  `persist: false`): before Undo it needs a phone push, the emulator's
  pull, purge and push, and a phone pull, and the 5 s cadence alone is
  longer. A variant on the phone (offline in the editor, the emulator
  purges, the phone trashes, then Undo after Sync now) found the note
  already gone: with `adb reverse` removed, the app's open connection
  went on syncing. `T101` gives the step an order that fits the
  notice; `D037` says how to take a USB phone offline.
