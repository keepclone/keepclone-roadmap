# Log — B122

## Assumptions

- `_writeANewNote` is the only caller of `createNote` under
  `mobile/lib`, and `+` its only trigger: held. A grep for
  `createNote\|_writeANewNote` under `mobile/lib` finds the definition
  in `core/core_notes.dart`, the call at `notes_list_screen.dart:329`
  and `onPressed: _writeANewNote` at `:815`, nothing else.
- `_Holding` is the only fake in `notes_list_new_note_test.dart` that
  holds an answer: held.

## Decisions taken

- The four veto rows of `30-plan.md` are the lead's decision
  (2026-10-07) and were taken as written.
- `_Holding` now takes the command type it holds (`_Holding<T>`) and
  its completer is `release`; the one existing user holds
  `Command_AddLabel` as before. No new fake.
- The lead asked for a test that a failed open releases the guard. A
  push that throws cannot be reached from a test without touching
  `_pushAndDrainOnReturn` (a Boundary): `OpenNotesView.pausedDuring`
  catches whatever the push throws, so `_writeANewNote` sees a normal
  return either way. The failed open a test can reach is the editor's
  own: its first read refused as `NoSuchNote`, so the editor closes
  itself (`_closeOnceGone`). That case is the third release test
  (`_Keep(goneAtFirstRead: true)`).
- The guard's body stays in `_writeANewNote` (one more `try` level)
  rather than moving to a helper: the trap "A new note's label goes on
  before its editor opens" names `_writeANewNote` as the function that
  awaits the label before the push.

## Each test can fail

- Guard check removed (`if (_writingANewNote) return;` deleted): both
  double-tap tests fail. With the editor assertion first:
  `Found 2 widgets with type "NoteEditorScreen"`, `Which: is too many`;
  with the command count first: `CreateNote ... has length: <2>`.
  So `skipOffstage: false` does count the editor under the other.
- Release removed (`finally {}`): all four release tests fail with
  `Expected ... CreateNote ... length: <2>`, `Actual ... <1>`.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran its own mutations and one probe of its own (no test holds the guard through the push animation; the criteria do not ask it). Nit from the review: "drawn as before" in the notes-list.md paragraph can read as history narration. Rebased by the lead onto main b8eebf11 (clean): tip 07a4b0fd; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1776 passed.
