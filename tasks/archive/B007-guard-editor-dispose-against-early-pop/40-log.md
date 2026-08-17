# Execution Log

## 2026-08-09 — agent — context read, status → in-progress

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
`schema.yml`, `instructions.md`, the root and frontend `CLAUDE.md`, and the
code: `note_editor_screen.dart`, `editor_session.dart`,
`note_repository.dart`, `test/notes/note_editor_screen_test.dart` and
`test/support/test_harness.dart`.

`depends_on` is empty, so nothing gates this.

Confirmed the finding. `_titleController` is a `late final` assigned inside
`EditorSession.open().then(...)`, and `dispose()` calls
`_titleController.dispose()` unconditionally one line below a null-guarded
`_session?.dispose()`. Popping before the future resolves therefore throws
`LateInitializationError`.

Reading the same lines turned up a **second consequence of the same early
pop**, which the description does not name: the `.then` callback runs
whether or not the state is still mounted. After an early pop it assigns
`_session` on a disposed `State`, so the `EditorSession` it just built is
never disposed — its `transactionStream` subscription stays open and
`DocumentRepository.flushPending` never runs for that note. That is the same
defect (the callback assumes it outlives nothing) and it is one line to fix
in the same place, so it is being fixed here rather than left as a
follow-up. Recorded in `30-plan.md`.

Design choice, of the two the Goal allows: **initialise the controller
eagerly**, not make it nullable. Nullable forces `_titleController!` at the
`TextField` and in `_onSessionChanged`, and the frontend `CLAUDE.md` says to
avoid `!`. Eager initialisation removes the failure mode instead of guarding
it — the field can no longer be unset, so `dispose()` needs no guard at all.
Acceptance criterion 2 asks for "the same null guard as the session"; the
guard becomes unnecessary rather than unwritten, which is what the Goal's
second option means.

Next: write the widget test first and watch it fail with the real
`LateInitializationError`, then fix.

## 2026-08-09 — agent — three tests that passed for the wrong reason

The test was written before the fix, and the first three versions of it
passed against the *unfixed* code. Each one taught something, so all three
are recorded rather than the last.

**1. Pump a frame, pop without settling.** The obvious reading of the
acceptance criterion, and it proves nothing: drift's in-memory `getNote`
resolves during the first `pumpWidget`, so the callback has already
assigned `_titleController` by the time the pop happens. The spinner
assertion does not catch this — `FutureBuilder` shows the spinner for one
more frame after its future completes, so a visible spinner is not evidence
of a pending future. Replaced with a `NoteRepository` subclass whose
`getNote` returns a `Completer`'s future, which puts the timing under the
test's control. That version failed with the real
`LateInitializationError: Field '_titleController@25227506' has not been
initialized`, which is the finding, reproduced.

**2. Eager controller, no `mounted` guard — still green.** Removing the
guard from the fixed code left the test passing, because the late callback
wrote `session.note.title` to the disposed controller and the note's title
was `''`, identical to the controller's. `ValueNotifier`'s setter returns
early on an equal value, so `notifyListeners` — and its
disposed-after-use assertion — never ran. The arriving session now carries
a title (`copyWith(title: 'Draft')`) so the write is real.

**3. A real write to a disposed controller — still green.** This one is a
property of `FutureBuilder`, and worth knowing. Its callback stays
subscribed to the future after the element is gone; it checks an identity
token and silently drops what it receives. So the assertion *does* throw,
the throw lands in `_sessionFuture`, and `FutureBuilder` swallows it. An
early pop can therefore hide any error raised on the resolution path — the
crash this task fixes was only ever visible because it happened in
`dispose()`, on the framework's own stack.

So there is no assertion available on the controller. The session's
disposal, however, has exactly one visible trace: `EditorSession.dispose`
calls `DocumentRepository.flushPending`. A `DocumentRepository` subclass
recording that call turns "the late session was disposed" into something a
test can state. With the guard removed it fails with
`Actual: []`; with the guard it passes.

`TestHarness` gained a `snapshotQueue` field, which both subclasses need to
construct. Nothing else about the harness changed.

Next: full suite, analyze, then the architecture doc.

## 2026-08-09 — agent — validated, status → review

`fvm flutter analyze` — no issues. `fvm flutter test` — **265 passed, 6
skipped**, the six being `test/integration/live_backend_sync_test.dart`
skipping itself with "no backend at http://localhost:8080", which is its
designed behaviour and unrelated to this change. `fvm dart format` reflowed
`initState`'s call chain, now that the callback is a name rather than a
block.

`frontend/doc/architecture.md` says the `EditorState` "lives exactly as long
as the editor screen is open". That is the invariant the early pop breaks,
so it now says so: intent, not something the types enforce, with
`_adoptSession` named as where it is caught. No ADR is touched — re-read
`doc/adr/README.md` to be sure; the session lifetime is described in the
component doc and decided by no ADR.

