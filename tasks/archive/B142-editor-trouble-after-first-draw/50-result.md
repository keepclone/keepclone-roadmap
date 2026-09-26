# Result — B142

Branch `fix/B142-editor-trouble-after-first-draw`, rebased onto
`9b04aae` (main after B151, T045 and T027; nothing under `mobile/`).
Tip **2ad2b39b**, three commits:

```text
c7691ab fix(editor): lock the note and say why when the core stops answering
72e1c4c fix(editor): lock on a stopped core whichever ask meets it first
2ad2b39b doc(editor): name the core not answering as the lock's second cause   (Closes B142)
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
fix(editor): lock on a stopped core whichever ask meets it first

A caret hold or a picture that met a core whose actor had stopped left
the editor editable: the hold only logged, the picture only said its
own sentence. CoreUnavailable lasts for the rest of the process, so the
next keystroke was sent into it and lost.

A hold now locks on CoreUnavailable and logs anything else once; a
picture's operation locks on any failure and still throws, so the pick
says what did not go on after the lock has said why. The fields keep
what they show under the lock, so what was lost can be copied out.
```

```text
doc(editor): name the core not answering as the lock's second cause

The editor's page said the lock came from a refused read alone. It now
says that a failure that is not a refusal locks the same way, which of
the editor's asks lock on it and which do not, the sentence it says,
that it is logged once at severe, and that the fields keep what they
show so what was lost can be copied out; the slice page names the
cause.

Closes B142
```

## Summary

One lock, two causes. `unreadable` is true while `readRefusal` **or**
`trouble` is set; `acceptsEdits`, the reconcile gate, `_changed` and
the screen read it unchanged, and B132's `_editable` follows through
`acceptsEdits` with no second gate. `_cannotRead`'s body became
`_lock()` (owed reconcile cleared, the fields' region cleared, notify),
shared by `_cannotRead` (refusal, warning by case) and the new
`_inTrouble` (first trouble kept, severe once with the error). `_show`
clears both.

**The fields keep what they show under either lock**, a character the
core never took included: a locked note still allows selection, so what
was lost stays visible to be copied out, and writing the note back over
it would destroy the only copy (the lead's call, round 1).

```yaml
locks on trouble after the draw, act lost where it carried one:
  keystroke / caret move Edit (_sendEdit -> _afterFailure)
  the reconcile (OpenNote, Note, ResolveCaret)
  refresh; readAgain -> null; labelsOnFile -> []
  _operation, _rewind, _changed (-> null); none throws any more
locks and still throws:
  a picture's attach or remove (_picture): the pick says the picture's
    sentence last; the rest of the pick is not sent (not taken)
locks on CoreUnavailable alone:
  HoldCaret; anything else a hold meets is logged once at warning,
    and nothing once locked
does not lock:
  leave / trashIt / deleteForever: unchanged (B153)
before the first draw: unchanged, "could not be opened" + Try again
```

The screen's `_sayItCannotBeRead` says the lock whenever `unreadable`;
`sayItCannotBeRead` takes a nullable refusal, null picking "The app
could not reach its own core, so this note cannot be edited." A
refusal's sentence wins where both are set. `_couldNotOpen` reads
`!isOpen && unreadable`.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  unreadable reads _trouble too; _lock shared by _cannotRead and
  _inTrouble; _holdInTrouble (locks on CoreUnavailable, else warns
  once); non-refusal arms in _sendEdit's onError (act lost for any
  failure), _reconcileNow, refresh, readAgain, labelsOnFile,
  _operation, _rewind, _changed, and _picture (locks, rethrows); _show
  clears _trouble; docs of trouble, unreadable, acceptsEdits,
  refusedAnAct, _putBack, _putBackBody, _changed, refresh, _operation,
  attachPicture
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayItCannotBeRead on unreadable, passing the refusal or null;
  _couldNotOpen on unreadable alone; _followTheLock's doc names the
  cause
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayItCannotBeRead(refusal: Failure?) — null is the core's sentence
mobile/test/notes/editor/open_note_editor_test.dart:
  _Core.stops/stopsAnswering, answersHoldsOtherwise, _stopped,
  _allButClose, _logged; group "a core that stops answering after the
  draw locks the editor" (18)
mobile/test/notes/editor/note_editor_screen_test.dart:
  _Note.stops, the two sentences; group "a core that stops under the
  drawn note locks it and says why" (5)
mobile/test/notes/editor/note_pictures_test.dart:
  _Note.attachThrows; "a picture that meets a stopped core locks the
  note ..." (1); "a delete that throws is logged as severe" now picks
  the NotePictures record, since the editor's lock logs once too
mobile/doc/architecture/editor.md:
  "A read no second read cures, or a core that does not answer, locks
  the editor": the second cause, which asks lock and how, the fields
  kept for copying, the sentence, the log, what is said before the
  first draw; trap binds unchanged
mobile/doc/slices/editor/editor.md:
  the lock sentence names the core not answering; anchor followed
```

## Tests

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found!
cd mobile && fvm flutter test      00:55 +1592: All tests passed! (base +1568; 24 new)
grep -n "drawn nowhere" open_note_editor.dart         nothing
grep -n "Timer\|Duration" open_note_editor.dart       nothing
git diff --stat 9b04aae -- core/ mobile/packages/ mobile/lib/core/
  mobile/lib/sync/ mobile/test/support/ frontend/
  mobile/lib/notes/editor/note_pictures.dart mobile/lib/notes/pictures/
                                                      empty
cairn arch check                   10 findings (unused), as at base
```

New tests. Unit ("a core that stops answering after the draw locks the
editor"): a keystroke …; a caret move …; a reconcile whose read meets
it …; a reconcile whose read is answered otherwise …; a mark …; a
checklist operation …; an undo …; a pin …; a repaint …; the more
sheet's read …; the # picker's read …; a picture that went on …; a
caret hold that meets it first locks …; a picture whose attach meets
it locks …; a caret hold answered otherwise … logged once at warning;
the lock is logged once at severe …; the lock sends nothing more …; a
first read that met it and a second that answers …. Widget ("a core
that stops under the drawn note locks it and says why"): a character
typed …; another device's edit …; a pin …; a tap on the locked note
and on a greyed pill …; a caret hold that meets it first says so ….
Pictures ("bringing a picture in"): a picture that meets a stopped
core locks the note ….

Red first, each round: at 417cf6b, 20 of the first 21 (the first
hold widget test was green there by design); at the round-1 tip, the
four new hold and picture tests. Mutations: lock dropped on an Edit
failure (4 red); `_operation` rethrowing (2 red); the hold's
`CoreUnavailable` arm and `_picture`'s `_inTrouble` dropped (4 red).
All in `40-log.md`. B133's lock group and "a note that could not be
read" pass unedited.

**No emulator step.** A failure after the draw needs the actor's
thread to die under an open note, which nothing on a device provokes on
demand; the widget tests drive the screen through the fake core, which
throws what the bridge's typed calls throw.

## Documentation

As listed. Left alone: the trash and gone sections, and B132's "Back
waits" section (the lock refuses a new pick through `acceptsEdits`, as
it already said for a locked note).

## Deviations

- **Plan defaults 5 and 6 overridden (the lead's call, round 1):** a
  caret hold locks on `CoreUnavailable` (default 5 had it only log),
  and a picture's operation locks on any failure and still throws
  (default 6 left pictures unchanged). `_picture` gains that one arm;
  its gates and `NoteTakesNoPictures` are B132's, untouched. The act is
  not marked lost for a picture: the pick's own sentence says it.
- An existing test in `note_pictures_test.dart` ("a delete that throws
  is logged as severe") now picks the `NotePictures` record rather than
  the only one: the lock logs the same failure once under
  `OpenNoteEditor`.
- Committed on the branch (the lead's instruction); status not moved
  and `roady task review` not run (the lead's).
- Each fix commit carries its tests, rather than tests first: the red
  runs are recorded in the log.
- A hold failing once the editor is locked logs nothing (the plan's SD
  "already locked"), so the lock's severe line stands alone.

## Findings

- **styled_reads_after_a_locking_act**: `_styled` calls `refresh()`
  after `_operation` even when the act just locked the editor, so a
  mark under a stopped core sends one more `Note` read, which fails and
  says nothing new. Bounded; B133's refresh_not_gated_by_the_lock.
- **more_sheet_over_the_lock** (review D3, for the lead to file): the
  more sheet's own stamp read can open the sheet over the lock's
  sentence.
- `_allButClose` in the tests stands for B153: a stopped core fails
  `CloseNote`, and `leave()` then throws out of `_asked`.
- Carried from the plan: a core that stops blocks the first back
  (`_asked` catches only `CoreRefused`) — B153 exists for it. "The app
  could not reach its own core" is now written a seventh way — T063.
