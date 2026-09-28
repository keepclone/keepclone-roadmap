# Let the editor's ways out leave, and say so, when the core has stopped

# Abstract

When the core has stopped after the note was drawn (`CoreUnavailable`:
the actor's thread is gone and every later command answers the same),
the editor's ways out do not leave. Back sends `CloseNote`, which
fails with something other than a refusal; `_asked` catches
`CoreRefused` only, so `leave()` throws, the screen's `_leave` never
reaches its pop, and nothing is said. The first back does nothing; a
second back pops only because the first already set `_left`. Delete
forever and Restore (the more sheet's, which leaves) stop the same
way. `B142` locks the editor and says why on the editor's other asks,
and leaves the ways out to this task.

# Context

## At e185e52

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  305-322 leave(): _left = true first, then _closeSession (and on a
    wordless new note _readHoldsNothing, which catches Object, then
    trash through _asked)
  383-390 _closeSession: _sessionClosed = true, then
    _asked(closeNote)
  392-399 _asked: catches CoreRefused only; CoreUnavailable and
    CoreAnsweredOtherwise escape
  1468-1472 restore(): through _changed, CoreRefused only
  1487-1497 trashIt / deleteForever -> _leaving: _left = true,
    _closeSession, then _asked(the act)
mobile/lib/notes/editor/note_editor_screen.dart:
  471-477 PopScope(canPop: false) -> unawaited(_leave())
  199-215 _leave: await restore (restoring), await leave(), then pop;
    a throw from either skips the pop and escapes the unawaited call
  753 onRestore: _leave(restoring: true) - restore throws, leave is
    never reached
  771-793 _trash: trashWindow first, which catches Object and says
    "The trash could not be read. Try again." - Delete does say
    something, but not what happened, and stays
  795-818 _confirmDeleteForever: deleteForever throws, no pop, nothing
    said
```

So, per way out, with the core stopped:

| Way out | First try | What is said | Second back |
| --- | --- | --- | --- |
| Back | stays | nothing | pops (`_left`) |
| Delete | stays (trash window read fails) | "The trash could not be read." | first back stays, second pops |
| Delete forever | stays | nothing | pops (`_left` set by `_leaving`) |
| Restore (more sheet) | stays | nothing | first back stays, second pops |

`B183` (decided 2026-09-29) makes the trash window a fixed 7 days;
whether the editor's Delete still reads it from the core first — the
read whose failure is this table's second row — is that task's
preparation to say.

Nothing is lost that the person could have kept: the core is gone, so
the close, the trash and the delete could not have been done either.
What is wrong is that the screen will not let go and does not say
why, and that a Delete forever that did nothing looks, after the
second back, like one that worked.

## A way out the table misses: the close on a deleted note

Added 2026-09-26, after `B142`. The table covers the ways out a
person takes. The editor also leaves on its own when the note is gone
(`NoSuchNote`, deleted for good elsewhere), and that path does not
await `leave()`:

```yaml
mobile/lib/notes/editor/note_editor_screen.dart, at 2ad2b39b:
  257-270   _closeOnceGone: unawaited(_editor.leave()), then pops the
            route and says the note was deleted
  151-157   dispose: unawaited(_editor.leave()) too
```

If the core stops between the `NoSuchNote` and that `CloseNote`,
`leave()` throws out of `_asked` (it catches `CoreRefused` only) into
an unawaited future: an uncaught async error, where the back path at
least stays put. The screen has already popped, so nothing is seen;
what is wrong is the uncaught error, and it is the same `_asked` fix.

## The tests' stand-in for this task

`B142`'s tests hold a stopped core away from `CloseNote` so they do
not meet this task's failure: `_allButClose` in
`mobile/test/notes/editor/open_note_editor_test.dart:2025` (used at
1737, 1964, 1981) and `note_editor_screen_test.dart:1190` (used at
376-419), each documented "what leaving does then is `B153`'s, not
these tests'". When this task lands they should stop every command,
`CloseNote` included, and `_allButClose` goes (`B142`'s `50-result.md`
names it for this task).

## Why after `B132` and `B142`

`B132` changes `leave()` to wait for a pick in flight before it
decides; `B142` adds the lock and its sentence ("The app could not
reach its own core, so this note cannot be edited...") for the other
asks. This task changes the same `leave()`/`_leaving` path and should
say the same fact in the same words, so it is shaped on top of both.
`B154` (a second back during a held leave) touches the same
`_left` answer; this task relies on the second back popping, and
whichever lands second keeps both.

## Milestone

Filed in v2.1, judged against v2.0's bar (data loss, a freeze, or met
weekly):

- **Not a freeze in that sense**: a second back always pops, and
  pressing back again is what a person does on Android when the first
  press seems not to take. The core stopping after the draw is itself
  rare (its recovery, `B047`, is v2.1), and nothing is lost that
  leaving could have saved.
- **Against it**: the first back is silent, and a person who sees no
  answer may not try again; a Delete forever that did nothing is
  indistinguishable afterwards from one that worked. If the maintainer
  reads a silent back as a freeze, it moves to v2.0 behind `B142`.

## Open questions

- Should a way out pop regardless when the core is gone (the session
  cannot be closed; there is nothing to wait for), or stay and say
  why? Keep has no counterpart: its local write does not fail.
- For Delete forever and Restore, which did nothing: pop and say it
  over the list, or stay with `B142`'s lock and sentence?
- Whether Delete's "The trash could not be read." should become the
  core-gone sentence when the cause is `CoreUnavailable`.

# Goal

With the core stopped, every way out of the editor answers the first
time it is used, and the person is told that what they asked for was
not done.

# Acceptance Criteria

- After the first draw, with the fake core answering `CoreUnavailable`
  to `CloseNote`, one back leaves the editor (or, if preparation
  decides otherwise, locks it and says why), and no error escapes the
  screen. A widget test drives it and fails at the base.
- Delete forever and the more sheet's Restore, failing the same way,
  answer on the first tap and say that the act was not done. Tested.
- A wordless new note's back with the core stopped leaves and does not
  say "Empty note discarded". Tested.
- A note gone (`NoSuchNote`) whose closing `CloseNote` then meets a
  stopped core raises no uncaught error. Tested.
- `_allButClose` is gone from both editor test files; the tests that
  used it stop every command and still pass.
- `mobile/doc/architecture/editor.md` says what a way out does when
  the core is gone.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- `B142`'s preparation, 2026-09-25/26: "not the ways out (`leave`,
  `trashIt`, `deleteForever`: a finding, after `B132`)" (its
  `10-description.md`, Decided).
- Re-read at e185e52 in filing (the lines above); not seen on a device.
- Widened 2026-09-26: `B142`'s `50-result.md` ("`_allButClose` in the
  tests stands for B153"); the gone close read at 2ad2b39b.
