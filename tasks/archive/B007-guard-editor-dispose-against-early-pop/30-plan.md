# Analysis

Position 11 of 34 in the v1 execution order.

A crash in dispose, ten minutes to fix, in the exact file F003 to F006 are
about to rewrite.

Refined against the code before execution. Two things the legacy prompt did
not know:

- **The early pop breaks two things, not one.** The
  `LateInitializationError` is the visible half. The other half is that
  `EditorSession.open(...).then(...)` runs whether or not the state is still
  mounted, so after an early pop the callback assigns `_session` on a
  disposed `State` and the session it just built is never disposed — its
  `transactionStream` subscription stays open and
  `DocumentRepository.flushPending` never runs for that note. Same defect,
  same four lines; fixed together rather than left behind.
- **Eager initialisation, not a nullable field.** The Goal allows either.
  Nullable forces `_titleController!` at the `TextField` and in
  `_onSessionChanged`, which the frontend `CLAUDE.md` tells us to avoid.
  Initialising the controller in the field declaration removes the failure
  mode rather than guarding it: the field can no longer be unset, so
  `dispose()` needs no guard.

# Implementation Strategy

Move the controller's creation to its declaration and set `.text` when the
session arrives. Give the `.then` callback a name — `_adoptSession` — since
it now decides ownership rather than just assigning fields, and have it
dispose a session that arrives after the screen is gone.

The test needs the session future to still be pending at the moment of the
pop. Pumping a frame and popping without settling is *not* enough: drift's
in-memory query resolves during the first `pumpWidget`, so the callback has
already run and nothing throws. A `NoteRepository` subclass whose `getNote`
returns a `Completer`'s future puts that timing under the test's control.

# Files to Modify

- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
- `frontend/test/notes/note_editor_screen_test.dart`
- `frontend/test/support/test_harness.dart` — expose `snapshotQueue`, which
  the test's repository subclasses need to construct.
- `frontend/doc/architecture.md` — it claims the `EditorState` "lives
  exactly as long as the editor screen is open", which is the invariant the
  early pop breaks.

# Task Checklist

- [x] Write the widget test first and watch it fail with the real
      `LateInitializationError`.
- [x] Initialise `_titleController` eagerly; set `.text` when the session
      resolves.
- [x] Dispose a session that arrives after the screen is gone.
- [x] Assert both halves: no throw, and the late session is disposed.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.
- [x] Correct the architecture doc's session-lifetime claim.

# Risks

- **A test that passes for the wrong reason.** The first attempt did exactly
  that. Every assertion here was checked by reverting the code it covers and
  watching it fail.
- **Nothing observable proves a session was disposed.** No widget, no
  listener, no row survives the pop. The flush its `dispose()` performs is
  the only visible trace, which is what the test asserts on.
