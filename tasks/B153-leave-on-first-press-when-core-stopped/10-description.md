# Leave the editor on the first press, and say so, when the core has stopped

# Abstract

When the app's core stops working after a note is on screen, pressing
back in the editor does nothing and says nothing; only a second back
leaves. Delete forever and Restore stop the same way, and a Delete
forever that did nothing then looks like one that worked. Nothing is
lost that leaving could have saved, but the person gets no answer and is
not told that what they asked for was not done.

# Context

## At 688e613c (re-read in preparation, after B142, B152 and B156)

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  444-466 leave(): _left = true first, then _closeSession (and on a
    wordless new note _readHoldsNothing, which catches Object, then
    trash through _asked)
  536-543 _closeSession: _sessionClosed = true, then _asked(closeNote)
  545-555 _asked: catches CoreRefused only; CoreUnavailable and
    CoreAnsweredOtherwise escape
  1877-1881 restore(): through _changed, which since B142 catches any
    failure, locks the editor on trouble and throws nothing
  1902-1914 trashIt / deleteForever -> _leaving: _left = true,
    _closeSession, then _asked(the act)
mobile/lib/notes/editor/note_editor_screen.dart:
  526-532 PopScope(canPop: false) -> unawaited(_leave())
  218-234 _leave: await restore (restoring), await leave(), then pop;
    a throw from leave skips the pop and escapes the unawaited call
  819 onRestore: _leave(restoring: true)
  849-879 _trash: TrashWindow first, which catches Object and says
    "The trash could not be read. Try again." - Delete does say
    something, but not what happened, and stays
  930-953 _confirmDeleteForever: deleteForever throws, no pop, nothing
    said
  270-284 _closeOnceGone and 165-178 dispose: unawaited(leave())
```

So, per way out, with the core stopped after the draw:

| Way out | First try | What is said | Then |
| --- | --- | --- | --- |
| Back | stays | nothing | a second back pops (`_left`) |
| Delete | stays (the window read fails) | "The trash could not be read. Try again." | first back stays, second pops |
| Delete forever | stays | nothing | the next back pops |
| Restore (more sheet) | stays | the lock's "The app could not reach its own core, so this note cannot be edited. What you typed last could not be kept." (since B142) | the next back pops |

`B183` (decided 2026-09-29) makes the trash window a fixed 7 days;
whether the editor's Delete still reads it from the core first is that
task's preparation to say. This task's answer for a `Trash` with no
answer holds either way.

Nothing is lost that the person could have kept: the core is gone, so
the close, the trash and the delete could not have been done either.
What is wrong is that the screen will not let go and does not say
why, and that a Delete forever that did nothing looks, after the
second back, like one that worked.

## A way out the table misses: the close on a deleted note

The editor also leaves on its own when the note is gone (`NoSuchNote`,
deleted for good elsewhere), and that path does not await `leave()`
(`_closeOnceGone`, and `dispose` too). If the core stops between the
`NoSuchNote` and that `CloseNote`, `leave()` throws out of `_asked`
into an unawaited future: an uncaught async error. The screen has
already popped, so nothing is seen; it is the same `_asked` fix.

## The tests' stand-in for this task

`B142`'s tests hold a stopped core away from `CloseNote`:
`_allButClose` in `mobile/test/notes/editor/open_note_editor_test.dart:2818`
(used at 2210, 2437, 2454) and `note_editor_screen_test.dart:1476`
(used at 438, 455, 469, 481), each documented "what leaving does then
is `B153`'s, not these tests'". When this task lands they stop every
command, `CloseNote` included, and `_allButClose` goes.

## Order

`B132` and `B142` are done. `B141` changes the same `leave()` (a new
note never drawn, and "Empty note discarded" only for a trash the core
took); this task lands after it. `B154` (a second back during a held
leave) relies on the second back popping, which this keeps. `B139`
changes `_followTheLock` in the same screen and is independent.

## Milestone

Filed in v2.1, judged against v2.0's bar (data loss, a freeze, or met
weekly): not a freeze in that sense, since a second back always pops;
against it, the first back is silent, and a Delete forever that did
nothing is indistinguishable afterwards from one that worked.

## Decided in preparation, by default

Keep has no counterpart: its local write does not fail. The defaults
follow the editor's own rules (`mobile/doc/architecture/editor.md`): a
way out leaves even when the core refuses its act ("a Trash the core
refused: the editor leaves"), the gone close says its sentence over
what is underneath, and B142's sentences name the core not answering.
Each is open to veto in `30-plan.md`.

- Decided: every way out leaves on its first use when the core does
  not answer. A failure that is not a refusal, met by a way out, is
  logged once and does not lock the editor, which is going.
- Decided: Delete forever, the More sheet's Restore, and a `Trash`
  that got no answer leave and say over the screen beneath that the
  act was not done: "The app could not reach its own core, so the note
  was not deleted." / "... was not restored." / "... was not moved to
  the trash."
- Decided: back says nothing more: leaving is what it asked for, and
  an act lost before it was said by the lock.
- Decided: Delete whose window read gets no answer stays, since
  nothing was asked yet, and says "The app could not reach its own
  core, so the note was not moved to the trash." in place of "The
  trash could not be read. Try again."; a refused window read keeps
  that sentence.

# Goal

With the core stopped, every way out of the editor answers the first
time it is used, and the person is told when what they asked for was
not done.

# Acceptance Criteria

- After the first draw, with the core answering nothing (every command
  meets `CoreUnavailable`), one back leaves the editor, says nothing,
  and no error escapes the screen. Tested, red at the base.
- Delete forever and the More sheet's Restore, the same way, leave on
  the first tap and say over the screen beneath that the note was not
  deleted, or not restored. Tested.
- A `Trash` that gets no answer leaves and says the note was not moved
  to the trash, with no Undo offered. Tested.
- Delete whose window read gets no answer stays and says the core
  sentence, without "Try again"; a refused window read still says "The
  trash could not be read. Try again." Tested.
- A wordless new note's back with the core stopped leaves and does not
  say "Empty note discarded". Tested.
- A note gone (`NoSuchNote`) whose closing `CloseNote` then meets a
  stopped core raises no uncaught error. Tested.
- `_allButClose` is gone from both editor test files; the tests that
  used it stop every command and still pass.
- `mobile/doc/architecture/editor.md` says what a way out does when
  the core does not answer.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- `B142`'s preparation, 2026-09-25/26: "not the ways out (`leave`,
  `trashIt`, `deleteForever`: a finding, after `B132`)" (its
  `10-description.md`, Decided).
- Re-read at e185e52 in filing, and at 688e613c in preparation (the
  lines above); not seen on a device.
- Widened 2026-09-26: `B142`'s `50-result.md` ("`_allButClose` in the
  tests stands for B153"); the gone close read at 2ad2b39b.
