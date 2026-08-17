# Execution Log

## 2026-08-12 — agent — context read, dependencies verified

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`, both
`CLAUDE.md` files, `frontend/doc/architecture.md` (EditorSession,
Persistence), and the code: `editor_session.dart`, `note_service.dart`,
`note_repository.dart`, `note_editor_screen.dart`, `label_service.dart`,
`label_repository.dart`, plus `editor_session_test.dart` and
`note_editor_screen_test.dart`.

Dependencies: `U001` **done**, `T016` **done**. Nothing blocks execution.

What the code actually shows, against the description:

1. `updateTitle` invents `DateTime.now()`; `NoteRepository.update` stamps its
   own. Two different times for one write, and the session keeps the wrong
   one.
2. `togglePinned` / `toggleArchived` patch only the boolean, so the session's
   `updatedAt` stays at the value it loaded — stale in the field
   `watchNotes` sorts by.
3. `addLabelNamed` / `removeLabel` patch `labelIds` the same way. Not named
   in the acceptance criteria, but the same mirror and the same Goal.
4. The *notes list* is already correct: it watches the database, and
   `NoteRepository.update` stamps `updatedAt` on every toggle. Only the
   session's copy was wrong. Acceptance criterion 3 is therefore an
   assertion to make, not a defect to fix.

## 2026-08-12 — agent — branch chosen: watch, not reload

`10-description.md` leaves the branch open (reload after each mutation vs.
watch the note); `20-prompt.md` names watching as the better one. Taking the
watch:

- Reload-after-mutation only fixes writes the session itself makes. A change
  from anywhere else — the labels screen, a purge, sync — still goes unseen
  until something happens to call `reloadNote()`.
- It is the same shape the notes list already uses, so `EditorSession` stops
  being the one place that reads notes differently from everything else.

Drift re-runs a watched query on **any** write to the tables it reads and
emits without comparing the result (`drift/src/runtime/executor/
stream_queries.dart`, `QueryStream.fetchAndEmitData` — `_lastData` is only a
cache, never an equality gate). So editing note B would wake an editor open
on note A. `watchNote` therefore ends in `.distinct()`; `Note` is `@freezed`
and compares by value.

## 2026-08-12 — agent — one thing beyond the acceptance criteria

The session mirrored the *label index* too, refreshing it by hand through
`reloadNote()` — which `NoteEditorScreen` had to remember to call after the
labels screen popped. With the note watched, the note half of `reloadNote()`
is dead and the method would have survived only as a misnamed label refresh.

Rather than leave that, the index is watched as well
(`LabelService.watchIndex`, which already existed and was unused), and
`reloadNote()` is removed. This deletes code instead of adding it, closes the
same defect class in the same class — a label renamed by sync under an open
editor was invisible before — and it is what "read note state rather than
mirror it" means once the last mirror is the one next to it. Recorded here
because it is one step past the acceptance criteria.

Next: implement `watchNote` down the note stack, then rework the session.

## 2026-08-12 — agent — implementation

- `NoteRepository.watchNote(id)` / `NoteService.watchNote(id)`, both
  `Stream<Note?>`. `getNote` and `watchNote` now share `_selectNote` and
  `_onlyNote`, so a note read once and a note watched cannot answer
  differently.
- `EditorSession` subscribes to both watches in its constructor and drops
  every `copyWith`. The mutators are now one-liners that write and let the
  row come back.
- `_showWhatArrived` no longer reloads the note: it swaps the document and
  nothing else, because the note arrives on its own.

## 2026-08-12 — agent — validation

`fvm flutter analyze`: no issues. `fvm flutter test`: **370 pass, 0 fail, 8
skipped** — the skips are `test/integration/live_backend_sync_test.dart`,
which skips itself with no backend running.

One failure on the way, in a test of mine rather than in the code: the new
ordering test seeded notes with the ids `older` and `newer`, and
`requireRecordIdShape` rejects any record id that is not a lowercase v4 UUID
(`doc/security.md` — an id shaped unlike its neighbours is a landmark in a
database dump). Seeded with UUIDs and named through locals instead.

Exactly one existing test needed a change: `togglePinned updates the note and
notifies listeners` now pumps the event queue. That is the honest cost of the
approach, and it is worth stating plainly — a mutation is visible one turn of
the event loop after it is awaited, not synchronously with it. Every widget
test passed untouched, because `pumpAndSettle` already covers that turn.

Also reverted: `fvm dart format .` reformatted three files this task never
touched (`sync/domain/record_gateway.dart`, `sync/sync_codec_test.dart`,
`sync/sync_engine_test.dart`) — they are committed unformatted on `main`.
Left as they were, so the diff stays this task's.

Docs updated: `frontend/doc/architecture.md` gains "The document is owned;
everything else is watched" under *EditorSession*, and a drift-stream bullet
under "A few things that bit us". No ADR is affected — ADR-0030's rule turns
on what a note owes, which this does not touch.
