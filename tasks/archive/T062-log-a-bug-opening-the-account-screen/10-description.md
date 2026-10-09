# Log what was thrown when a screen over the notes list will not open

# Abstract

When the account screen, settings, the editor or the sync screen cannot
be pushed over the notes list, the list says it could not be opened and
nothing reaches the log. A push throws only on a bug, so the developer
who should fix it never sees it, and the person, told to try again, hits
the same bug. The thrown error and its stack trace should be logged.

# Context

```yaml
at 8d61bb13:
  mobile/lib/notes/list/open_notes_view.dart pausedDuring:
    pause; try await elsewhere(); return true;
    on Object -> return false;        # the error is dropped here
    finally resume
  mobile/lib/notes/list/notes_list_screen.dart:
    _covered:      counts the cover, calls pausedDuring
    _theAccount:   false -> "Your account could not be opened. Try again."
    _theSettings:  false -> "Settings could not be opened. Try again."
    _runCovered:   false -> "That screen could not be opened. Try again."
                   (the editor's pushes and the sync surfaces' routes)
  mobile/lib/main.dart _theAccount, _theSettings:
    a plain Navigator.push. Its future completes when the route is
    left; a throw inside the pushed screen does not reach it. What
    reaches the catch is a throw at the push itself: a bug.
  logging anywhere in mobile/lib/notes/list/: none
```

**The finding is broader than the account.** Every route over the list
goes through the one catch in `pausedDuring`, so the account, settings,
the editor and the sync screen all lose the error the same way. One log
line there covers all four.

**The sentence stays.** `mobile/doc/architecture/notes-list.md` ("The
list pauses while another route is on top") says a route that throws
leaves the list live and the screen says it could not open it. The
person tapped and saw nothing open; saying so is honest. That matches
how the editor answers an unexpected throw: a `SEVERE` log line with the
error and stack trace, and a sentence for the person
(`note_editor_screen.dart`, the trash window). The `finally` stays too:
it is what keeps the list live after a throw.

**The archive comment is gone.** The sentence the task first named
("the ids and the messenger are read before the write") was removed
from `_archiveSelection` by `468176d1`. The comment there now names
only the ids, which the selection bar reads before the write; it is
true, and nothing is left to correct.

Closing the account does not reach this catch: the account screen's
`popUntil` after sign-out and the open phase's pop of every route
(`B069`) complete the push's future normally.

# Goal

A route over the notes list that throws while being opened leaves its
error and stack trace in the log, where a developer reads it.

# Acceptance Criteria

- A route over the list that throws (the account, settings, the
  editor's push, the sync surfaces' run) writes one `SEVERE` record
  carrying the thrown error and its stack trace, and no note text.
- The list still says its sentence for that route, once, and stays
  live afterwards.
- A route that is left normally logs nothing.
- `mobile/doc/architecture/notes-list.md` says the throw is logged.
- `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test` and
  `cairn arch check` are clean.

# Evidence

- `F118`'s verification: the account finding
- `mobile/lib/notes/list/open_notes_view.dart` `pausedDuring`, and
  `notes_list_screen.dart` `_covered`, `_theAccount`, `_theSettings`,
  `_runCovered`, at `8d61bb13`
- `git log -S"messenger are read"` on `notes_list_screen.dart`: added
  by `aee658b7`, removed by `468176d1`
