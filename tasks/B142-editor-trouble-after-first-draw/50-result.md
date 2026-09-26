# Result — B142

Branch `fix/B142-editor-trouble-after-first-draw`, cut from `417cf6b`
(main with B132). Tip **3a64905**, two commits:

```text
1b333c1 fix(editor): lock the note and say why when the core stops answering
3a64905 doc(editor): name the core not answering as the lock's second cause   (Closes B142)
```

## Commit

Committed on the task branch as the lead asked; the messages:

```text
fix(editor): lock the note and say why when the core stops answering

After the note was drawn, a keystroke, the reconcile or a repaint that
met a core that did not answer kept the failure in a field nothing
drew, and a button's act threw it uncaught. The fields went on taking
text that the core would never keep, and nothing was said.

Such a failure now locks the editor through the lock a refusal no read
cures already uses, one predicate for both causes, and the screen says
the core could not be reached, adding that the last act was lost where
one was. A caret hold that meets it only logs; pictures and the ways
out are unchanged.
```

```text
doc(editor): name the core not answering as the lock's second cause

The editor's page said the lock came from a refused read alone. It now
says that a failure that is not a refusal locks the same way, which of
the editor's asks lock on it and which do not, the sentence it says,
and that it is logged once at severe; the slice page names the cause.

Closes B142
```

## Summary

One lock, two causes. `unreadable` is true while `readRefusal` **or**
`trouble` is set; `acceptsEdits`, the reconcile gate, `_changed` and
the screen read it unchanged, and B132's `_editable` follows through
`acceptsEdits` with no second gate. `_cannotRead`'s body became
`_lock()` (owed reconcile cleared, fields put back with no region,
notify), shared by `_cannotRead` (refusal, warning by case) and the new
`_inTrouble` (first trouble kept, severe once with the error). `_show`
clears both.

```yaml
locks on trouble after the draw, act lost where it carried one:
  keystroke / caret move Edit (_sendEdit -> _afterFailure)
  the reconcile (OpenNote, Note, ResolveCaret)
  refresh; readAgain -> null; labelsOnFile -> []
  _operation, _rewind, _changed (-> null); none throws any more
does not lock:
  HoldCaret: logged once at warning, nothing once locked
  pictures: unchanged (their refresh no longer throws, so a picture
    that went on is answered as on, and the editor locks)
  leave / trashIt / deleteForever: unchanged (B153)
before the first draw: unchanged, "could not be opened" + Try again
```

The screen's `_sayItCannotBeRead` says the lock whenever `unreadable`;
`sayItCannotBeRead` takes a nullable refusal, null picking "The app
could not reach its own core, so this note cannot be edited." A
refusal's sentence wins where both are set.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  unreadable reads _trouble too; _lock shared by _cannotRead and
  _inTrouble; _holdInTrouble; non-refusal arms in _sendEdit's onError
  (act lost for any failure), _reconcileNow, refresh, readAgain,
  labelsOnFile, _operation, _rewind, _changed; _show clears _trouble;
  docs of trouble, unreadable, acceptsEdits, refusedAnAct, _changed,
  refresh, _operation
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayItCannotBeRead on unreadable, passing the refusal or null;
  _followTheLock's doc names the cause
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayItCannotBeRead(refusal: Failure?) — null is the core's sentence
mobile/test/notes/editor/open_note_editor_test.dart:
  _Core.stops/stopsAnswering, _stopped, _allButClose, _logged; group
  "a core that stops answering after the draw locks the editor" (16)
mobile/test/notes/editor/note_editor_screen_test.dart:
  _Note.stops, the two sentences; group "a core that stops under the
  drawn note locks it and says why" (5)
mobile/doc/architecture/editor.md:
  "A read no second read cures, or a core that does not answer, locks
  the editor": the second cause, which asks lock and which do not, the
  sentence, the log; trap binds unchanged
mobile/doc/slices/editor/editor.md:
  the lock sentence names the core not answering; anchor followed
```

## Tests

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found!
cd mobile && fvm flutter test      01:39 +1589: All tests passed! (base +1568; 21 new)
grep -n "drawn nowhere" open_note_editor.dart         nothing
grep -n "Timer\|Duration" open_note_editor.dart       nothing
git diff --stat 417cf6b -- core/ mobile/packages/ mobile/lib/core/
  mobile/lib/sync/ mobile/test/support/ frontend/     empty
git diff --stat 417cf6b -- mobile/lib/notes/editor/note_pictures.dart
  mobile/lib/notes/pictures/                          empty
cairn arch check                   10 findings (unused), as at base
```

New tests (unit, "a core that stops answering after the draw locks the
editor"): a keystroke …; a caret move …; a reconcile whose read meets
it …; a reconcile whose read is answered otherwise …; a mark …; a
checklist operation …; an undo …; a pin …; a repaint …; the more
sheet's read …; the # picker's read …; a picture that went on …; a
caret hold … logged once at warning; the lock is logged once at severe
…; the lock sends nothing more …; a first read that met it and a
second that answers …. Widget ("a core that stops under the drawn note
locks it and says why"): a character typed …; another device's edit
…; a pin …; a tap on the locked note and on a greyed pill …; a caret
hold that meets it alone ….

Red at the base: 20 of the 21 (the widget hold test is green at the
base by design); failing lines in `40-log.md`. Mutations (lock dropped
on an Edit failure: 4 red; `_operation` rethrowing: 2 red) in
`40-log.md`. B133's lock group and "a note that could not be read"
pass unedited; the only edits to existing test code are the fakes'
knob.

**No emulator step.** A failure after the draw needs the actor's
thread to die under an open note, which nothing on a device provokes on
demand; the widget tests drive the screen through the fake core, which
throws what the bridge's typed calls throw.

## Documentation

As listed. Left alone: the trash and gone sections, and B132's "Back
waits" section (the lock refuses a new pick through `acceptsEdits`, as
it already said for a locked note).

## Deviations

- Committed on the branch (the lead's instruction); status not moved
  and `roady task review` not run (the lead's).
- One fix commit carrying its tests, rather than tests first: the red
  run is recorded in the log.
- The plan's unit claim "the field back to what the note held" is not
  what the reused `_putBack` does (it keeps what the field shows, the
  region cleared, as B133's lock does); tested as it behaves.
- A hold failing once the editor is locked logs nothing (the plan's SD
  "already locked"), so the lock's severe line stands alone.

## Findings

- **locked_field_keeps_the_lost_character**: under either lock the
  field keeps what the person typed last (`_putBack` writes `_shown`),
  while the sentence says it could not be kept. Same under B133's lock
  since it landed.
- **styled_reads_after_a_locking_act**: `_styled` calls `refresh()`
  after `_operation` even when the act just locked the editor, so a
  mark under a stopped core sends one more `Note` read, which fails and
  says nothing new. Bounded; B133's refresh_not_gated_by_the_lock.
- Carried from the plan: a core that stops blocks the first back
  (`_asked` catches only `CoreRefused`) — B153 exists for it. "The app
  could not reach its own core" is now written a seventh way — T063.
