# Analysis

Position 30 of 34 in the v1 execution order.

Last feature in: it needs B004's trashedAt and F003's menu, and it is what
finally makes the deletion path run outside tests.

Depends on B004, F003. Both are `done`.

## What is already there

Everything below the UI. `NoteService.trash/restore` write the stamp and
queue the note as an ordinary snapshot; `trashedPastWindow` and
`SyncEngine._purgeFinishedRecords` run the retention window and issue
`DELETE /sync/records/{id}`; `NoteRepository.watchNotes` already filters
`trashedAt.isNull()`, so a trashed note leaves the list on its own with
nothing in the list layer to change.

What is missing is one call. `_MoreButton`'s exhaustive switch in
`editor_bottom_bar.dart` sends `NoteAction.delete` to
`showNotYetImplementedDialog`.

## Where the call belongs

Not in the bar. Trashing needs `NoteService`, the route to pop and a
messenger for the undo — none of which the bar has, and the bar is
deliberately built from facts and callbacks so a widget test can drive it
without a session, a database and a sync module behind it. So the bar gains
an `onDelete` callback beside `onUndo`, `onRedo` and `onMarkup`, and
`NoteEditorScreen` owns what happens: trash, pop, offer the undo.

## Read-only

Delete has to join the entries `readOnly` disables. Trashing writes
`trashed_at` into the note row and queues a snapshot exactly like a pin or
an archive, so on a note this device may not write it would queue a row the
gate holds and make "read-only" a lie
(`doc/adr/0024-unapplicable-records-are-quarantined.md`; the same reasoning
is already written into `NoteEditorScreen`'s class comment).

`NoteAction` says which of its entries write, rather than the sheet keeping
a list of them: the sheet's rule is "read-only disables what would write",
and which entries those are is the action's own property.

# Implementation Strategy

Wire the existing service call to the existing menu entry, and prove the
path end to end against a real backend.

# Files to Modify

- `frontend/lib/notes/presentation/note_editor/widgets/note_actions_sheet.dart`
  — `NoteAction.writes`, so `readOnly` covers delete as well as labels.
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart`
  — `onDelete` callback; `NoteAction.delete` stops being a placeholder.
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
  — trash, pop, undo snackbar.
- `frontend/test/notes/editor_bottom_bar_test.dart`
- `frontend/test/notes/note_editor_screen_test.dart`
- `frontend/test/integration/live_backend_sync_test.dart` — the whole path
  against a real server.
- `frontend/doc/architecture.md` — the bottom bar section and "What's not
  here (yet)".

# Task Checklist

- [ ] `NoteAction.writes`, and the sheet disabling on it.
- [ ] `EditorBottomBar.onDelete`, replacing the placeholder dialog.
- [ ] `NoteEditorScreen` trashes, pops and offers an undo.
- [ ] Widget tests: the bar calls back, the screen trashes and pops, the
      undo restores, a read-only note refuses.
- [ ] Integration test: trashed snapshot reaches a sibling, the retention
      window expires it, `DELETE /sync/records/{id}` purges it, and the
      sibling forgets it.
- [ ] `fvm flutter analyze` and `fvm flutter test`.
- [ ] Architecture doc follows the code.

# Risks

- **The snackbar has to outlive the editor.** It is shown through the root
  `ScaffoldMessenger`, which the pop does not take with it; a messenger
  read after the pop would be the wrong one.
- **The undo is a restore, not an unwind.** It clears the stamp and queues
  a second snapshot, which is what makes it correct on every other device
  too — but it means the note comes back with `updatedAt` moved.
