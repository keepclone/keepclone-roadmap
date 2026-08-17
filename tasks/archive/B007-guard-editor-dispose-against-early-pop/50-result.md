# Commit

```text
fix(frontend): survive a note popped while it is still opening

_titleController was a late final assigned inside
EditorSession.open().then(...), and dispose() disposed it
unconditionally one line below a null-guarded _session?.dispose().
Popping the editor before the note loaded threw
LateInitializationError.

The controller is now created with the state. A field that always
exists is one dispose() cannot get wrong, which is the version of the
fix that removes the failure mode rather than guarding it -- and it
keeps the TextField free of `!`.

The same early pop broke a second thing the crash was hiding. The
callback runs whether or not the state is still mounted, so it assigned
_session on a disposed State and the session it had just built was
never disposed: its transactionStream subscription stayed open and the
note's pending document write was never flushed. Named _adoptSession,
it now disposes a session that arrives after the screen is gone --
it is the last code that will ever hold it.
```

# Summary

Opening a note is asynchronous; the screen can be popped before it
finishes. Two things assumed it could not.

The visible one is the crash the task names. `_titleController` was assigned
inside the `.then` callback and disposed unconditionally, one line below a
`_session?.dispose()` that *was* null-guarded — the case was considered for
one field and missed for the other. The controller is now created with the
state and takes the title when the session arrives, so `dispose()` has
nothing to guard.

The invisible one was underneath it. The `.then` callback assumed it would
never outlive its `State`. After an early pop it wrote `_session` on a
disposed one, so the `EditorSession` it had just constructed was left with
no owner: subscription open, document unflushed, once per early pop. It is
now disposed where it arrives.

# Changes

- **`frontend/lib/.../note_editor/note_editor_screen.dart`** —
  `_titleController` moves from `late final`, assigned in the callback, to a
  `final` initialised in its declaration; the callback sets `.text`. The
  callback itself becomes `_adoptSession`, which is named for the decision
  it now makes: adopt the session, or dispose it because nothing else can.
  `dispose()` is unchanged, and correct for the first time.

# Tests

`fvm flutter test` — **265 passed, 6 skipped**. The six are
`test/integration/live_backend_sync_test.dart` skipping itself with *"no
backend at http://localhost:8080"*, which is how it is designed to behave
without a server. `fvm flutter analyze` — no issues.

One test added, `popping the editor while the session is still opening`, and
it took four attempts to make it mean anything — three earlier versions
passed against the unfixed code. `40-log.md` has the detail; the short form:

- Popping without settling does not reproduce the bug, because drift's
  in-memory `getNote` resolves during the first `pumpWidget`. A visible
  spinner is not evidence of a pending future — `FutureBuilder` shows one
  for a frame after its future completes. A `NoteRepository` subclass
  returning a `Completer`'s future puts the timing under the test's control.
- The arriving session carries a non-empty title on purpose. With the
  note's default `''` the late write to the controller equals its current
  value, `ValueNotifier` returns early, and the path under test never runs.
- **Nothing thrown on the resolution path is observable.** `FutureBuilder`
  stays subscribed to its future after the element is gone and silently
  drops what arrives, so an exception there disappears. That is also why
  this bug was reportable at all: it threw in `dispose()`, on the
  framework's own stack, where nothing swallows it.

So the assertion is not on the controller but on the one visible trace a
disposed session leaves: `EditorSession.dispose` calls
`DocumentRepository.flushPending`, and a recording subclass turns "the late
session was disposed" into something a test can state. Both halves of the
fix were confirmed by reverting them and watching the test fail —
`LateInitializationError` without the eager controller, `Actual: []` without
the `mounted` guard.

`test/support/test_harness.dart` exposes `snapshotQueue`, which both
subclasses need to construct. No behaviour of the harness changed.

# Documentation

- **`frontend/doc/architecture.md`** — the `EditorSession` section claimed
  the `EditorState` "lives exactly as long as the editor screen is open".
  That is the invariant this bug broke, so it now says that the claim is the
  intent rather than something the types enforce, and names `_adoptSession`
  as where a session outliving its screen is caught.
- **No ADR change.** `doc/adr/README.md` was re-read to check: the session's
  lifetime is described in the component doc and decided by no ADR, and
  nothing here reverses a recorded decision.

# Follow-up

- **The screen still cannot cancel an open.** Disposing the session on
  arrival is the correct end of the story, not the cheapest — a note popped
  immediately still reads its row, its document and the label index before
  anything notices. Harmless at prototype scale and not worth a
  cancellation mechanism today.
- **F003 to F006 rewrite this file.** They should keep `_adoptSession`'s
  guard, or drop it deliberately. The test will say if they do neither.
