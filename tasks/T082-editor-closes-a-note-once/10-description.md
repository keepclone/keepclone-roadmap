# Test that the editor tells the core only once that a note is closed

# Abstract

However the editor is left, it tells the core once that it is done with
the note, and a flag makes sure it is only once. No test checks the
flag: removing it leaves every editor test green. Yet the editor can be
ended twice, by trashing or deleting the note after it began leaving or
by tapping trash twice, so the flag matters and nothing guards it.

# Context

Found in `B120`'s second review (r2), 2026-09-25, at bf4e65d; re-read
at f39b230.

```yaml
mobile/lib/notes/editor/open_note_editor.dart at f39b230:
  157-162 _closed and _sessionClosed: "Whether `CloseNote` has been
    sent. Only [_closeSession] sets it."
  259-275 leave(): guarded by _left
  321-328 _closeSession: `if (_sessionClosed) return;` then
    _sessionClosed = true and CloseNote
  1296-1307 trashIt / deleteForever -> _leaving: sets _left = true and
    calls _closeSession, but never checks _left, so a second trash tap
    or a delete after leave() reaches _closeSession again
the mutation (B120 r2): delete lines 323-325's guard; `fvm flutter
  test test/notes/editor/` stays green
```

Re-read at adbb5139 (preparation, 2026-10-10); the lines moved, the
shapes did not:

```yaml
mobile/lib/notes/editor/open_note_editor.dart at adbb5139:
  210-212   _sessionClosed, _left
  483-528   leave(): returns at once when _left is set
  590-607   _closeSession: the guard at 602-604
  2101-2125 trashIt, deleteForever, _leaving: sets _left, never
            reads it, and calls _closeSession
mobile/test/notes/editor/open_note_editor_test.dart at adbb5139:
  400-455   group "the session is closed exactly once, whatever ends
            the screen": trashIt then leave, deleteForever then
            leave, restore then leave, leave twice. Each second call
            stops at leave()'s _left check, so none reaches the guard
```

What a second `CloseNote` does in the core, read in the code: it is
not refused. `close_note` (`core/.../application/editor.rs:192`,
`account/notes.rs:406`) removes the session if there is one and
answers `Done`. The core keeps no count of sessions (the doc on
`open_note`, `editor.rs:166-170`), so a second `CloseNote` would close
a session another screen opened on the same note since, and retire
that screen's views. The test pins the shell's promise either way:
"`CloseNote` is sent by this exactly once" (the doc on `leave()`).

The screen asks `finishing` before it trashes
(`note_editor_screen.dart:1094`), so a second trash tap stops there.
The class promises once to any caller, and the test drives the class.

# Goal

Deleting the `_sessionClosed` guard turns a test red.

# Acceptance Criteria

- A test ends the editor twice — `leave()` then `trashIt()`, and
  `trashIt()` twice — and asserts exactly one `CloseNote` for the note
  on the fake core.
- With the guard at `_closeSession` removed the test fails (checked
  once by hand, said in the result).
- The mobile gate is clean.

# Evidence

- Source: `B120`'s review r2, 2026-09-25.
- `mobile/lib/notes/editor/open_note_editor.dart:157-162, 255-275,
  321-328, 1296-1307` (at f39b230)
- `mobile/test/notes/editor/`: green with the guard removed
- Re-read at adbb5139 in preparation, 2026-10-10 (Context above)
