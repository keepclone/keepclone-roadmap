# Pin that the editor sends CloseNote once, whatever ends it twice

# Abstract

Every way out of the editor ends the note's session through one
method, and that method sends `CloseNote` only the first time. The
flag that makes it "only the first time" has no test: removing it
leaves every editor test green. Two ways of ending the editor twice
are reachable — trashing or deleting after the screen began leaving,
and tapping trash twice — so the flag is load-bearing and unguarded.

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

What a second `CloseNote` does in the core — refused `NoteNotOpen`
(swallowed by `_asked`), or closing a session another screen opened
on the same note since — is not established here; the test pins the
shell's promise ("`CloseNote` is sent by this exactly once", the doc
on `leave()`, 255-258) either way.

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
