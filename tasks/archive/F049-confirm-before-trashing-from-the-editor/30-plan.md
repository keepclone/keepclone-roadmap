# Plan — F049

## Analysis

### How the retention window reaches a widget today

`ClientSettings.trashWindow` defaults to 7 days and is one of a closed set
of 7/14/30 (`settings/domain/client_settings.dart`). `SettingsService`
exposes it two ways:

* `watch()` — a stream, for anything that must correct itself while on
  screen.
* `current` — a synchronous snapshot the service keeps live from its own
  subscription, written for "a caller that needs one *now*"
  (`settings_service.dart:48-61`).

`TrashBanner` takes a plain `Duration window` and renders `${window.inDays}
days`. It is handed one: `TrashScreen` → `TrashCubit`, which seeds
`TrashState.trashWindow` from `settingsService.current.trashWindow` and then
follows `settingsService.watch()`, because the banner sits under an open
screen another device can change the window beneath. `NotesModule` reads the
same `current` through a closure for purge eligibility
(`notes_module.dart:45`).

`NoteEditorScreen` has no settings dependency at all today.

### Decision 1 — the editor reads settings, it is not handed a Duration

**`NoteEditorScreen._trashNote` does
`context.read<SettingsService>().current.trashWindow`** and passes the
`Duration` to the confirmation.

* `SettingsService` is already in the tree everywhere the editor is:
  `SettingsModule.providers` in the app, and `TestHarness.wrap` in tests.
  No wiring changes.
* Presentation already reads it this way —
  `auth/presentation/recovery_kit_banner.dart:44,56`. This is not a new
  pattern.
* A dialog is a one-shot read taken at the moment of the tap. It has no
  reason to correct itself mid-dialog, so `current` is the right one of the
  two accessors and no cubit or stream is warranted.
* The alternative — a `Duration` handed down — would put the window on
  `EditorBottomBar`, which is deliberately built "from facts... so that it
  can be driven from a test without a session, a database and a sync module
  behind it" (`editor_bottom_bar.dart:35-38`). Delete already belongs to the
  screen and not the bar; the window belongs with it.

**The read happens before the `await`**, beside the navigator and the
messenger, for the reason those are read early: `use_build_context_
synchronously`, and a context whose route is about to be gone.

### Decision 2 — the undo snackbar stays

A confirmation and an undo answer different mistakes: the dialog catches a
tap the user did not mean, the snackbar catches a decision they change after
the note is already gone from the list. Nothing in the code argues against
keeping both — the undo is a `restore` that clears the stamp and queues a
snapshot of its own, so it is the only affordance that reverses a trash that
has already reached the other devices. It is also already covered by a test
and asserted by `golden_path_check.py`.

### Where the change bites outside `lib/`

* **`frontend/tool/golden_path_check.py`** — `step_delete` taps `DELETE`
  and immediately waits for `TRASH_NOTICE`; the dialog stops it and the
  check fails on a device with no test noticing beforehand.
* **`frontend/test/notes/note_editor_screen_test.dart`** — the
  `deleteFromTheList` helper (line 416) taps `Delete` and settles. Three
  existing tests in that group go through it.

## Implementation strategy

Add the question to the file that already holds this app's confirmations,
call it from the one place that trashes from the editor, and fix everything
that asserted the old flow.

`_confirm` in `trash_confirmations.dart` already produces exactly the
required shape — title, message, `Cancel`, a named action, and `null → false`
on a barrier dismiss, which is what makes "tapping outside leaves the note
untouched" free.

The window is always plural (7, 14 or 30), so no singular/plural branch.

## Files to modify

| File | Change |
| --- | --- |
| `frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart` | Add `confirmTrashNote`; rewrite the library doc comment, which currently says the file only asks before a purge |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | Import `SettingsService`; `_trashNote` reads the window, asks, returns on `false`; **rewrite the doc comment at 227-239**, which argues there is nothing here to confirm |
| `frontend/test/notes/note_editor_screen_test.dart` | Confirm inside `deleteFromTheList`; four new tests (below) |
| `frontend/tool/golden_path_check.py` | `step_delete` waits for the dialog and confirms; add the dialog title as a constant beside `DELETE` |
| `frontend/doc/architecture/editor-screen.md` | "Nothing asks for confirmation and nothing waits for the server" — correct the first half, keep the second |
| `frontend/doc/architecture/trash.md` | One clause: the window is now named in two places, and both take it from settings rather than a literal seven |

Not touched: `doc/adr/0013`, the trash screen, `confirmDeleteForever`,
`confirmEmptyTrash`, `EditorBottomBar`, anything in `backend/`.

## Tests

All in `frontend/test/notes/note_editor_screen_test.dart`, in the existing
group `delete, which is the one action that ends the screen`, written with
`testWithHarness` and asserted with `package:checks`.

First, **update the `deleteFromTheList` helper** to tap the sheet's `Delete`
and then the dialog's, so the three existing tests in the group keep proving
what they prove. Scope the second tap with
`find.descendant(of: find.byType(AlertDialog), matching: find.text('Delete'))`
rather than a bare `find.text('Delete')`, so the helper cannot be satisfied
by the sheet row it just tapped.

Then add:

1. `'asks before it trashes, naming the account's window'` — the dialog
   shows `Delete note?` and a body ending `after 7 days.`, and the note is
   still untrashed while it is open.
2. `'cancelling leaves the note alone and the editor open'` — tap `Cancel`;
   `trashedAt` is null and `find.byType(NoteEditorScreen)` is not empty.
3. `'dismissing the question is a no'` — `tester.tapAt(const Offset(5, 5))`
   on the barrier; same two assertions.
4. `'a longer window is the one the question names'` —
   `await harness.settingsService.setTrashWindow(const Duration(days: 30))`
   before opening, then assert the body ends `after 30 days.`.

`trash_confirmations.dart` gets no test of its own: it is driven through the
editor, which is the boundary a user meets.

## Task checklist

1. Add `confirmTrashNote` and rewrite the library doc comment in
   `trash_confirmations.dart`.
2. Wire it into `_trashNote`, reading the window before the `await`.
3. Rewrite the `_trashNote` doc comment.
4. Update `deleteFromTheList`; add the four tests.
5. `cd frontend && fvm flutter test` and `fvm flutter analyze` — both clean.
6. Update `step_delete` in `golden_path_check.py`.
7. Update `editor-screen.md` and `trash.md`.
8. `fvm dart format .`.

## Risks

* **`find.text('Delete')` ambiguity.** The sheet row and the dialog action
  carry the same label. They are never on screen together — the sheet pops
  before `onDelete` runs — but a `pumpAndSettle` landing mid-transition would
  make it flaky, hence the scoped finder.
* **The golden path is the one thing no test covers.** If step 6 is skipped
  nothing goes red; the check simply stops working on a device. It must go
  in this commit.
* **The read-only path must stay unchanged.** On a note this device may not
  write, the sheet's Delete is already disabled (`NoteAction.delete` has
  `writes: true`), so no dialog can open. The existing test
  `'a note this device may not write cannot be deleted'` must still pass
  through the updated helper — a helper that *requires* a dialog would break
  it, so it must tolerate one not appearing, or that test must drive the
  sheet itself.
