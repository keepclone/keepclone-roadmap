# Result — F049

## Commit

```text
feat(editor): ask before the more menu trashes a note

Delete in the editor's more sheet trashed the note, popped the screen
and offered an undo, with nothing asked in between. The argument for
that was that trashing is reversible — but it is only reversible
here, only until the account's retention window elapses, and in the
meantime the note is gone from every device. The undo was a snackbar
that lasts seconds against a rule that lasts a week. The undo stays:
the dialog catches a tap the user did not mean, the snackbar catches
a decision they change once the note is out of the list.

Closes F049.
```

## Summary

`confirmTrashNote` joins the two purge questions in
`trash_confirmations.dart`, and `NoteEditorScreen._trashNote` asks it before
it writes. Everything after a `true` is what the screen did before, to the
line.

**The window is read, not assumed.** `SettingsService.current.trashWindow`
gives the dialog `${window.inDays} days`, so a device that has pulled a
longer window says the longer one — the reason `TrashBanner` already renders
it that way. `current` rather than `watch()`: a dialog is a one-shot read
taken at the moment of the tap and has no reason to correct itself while it
is up, which is also why no cubit was added. The read sits beside the
navigator and the messenger, before the first `await`, because all three come
from a context whose route is about to be gone.

**`EditorBottomBar` is untouched.** Delete was already the screen's — the bar
has neither the route to pop nor a messenger to offer the undo on, and now
nor the settings to name the window — so the bar goes on reporting the choice
through `onDelete` and knowing nothing about what it costs. A `Duration`
handed down would have put the account's settings on a widget deliberately
built from plain facts.

**Tapping outside the dialog needed no code.** `_confirm` already returns
`choice ?? false`, so a barrier dismiss is a "no" by construction; the
criterion is covered by a test rather than by a branch.

Untouched, deliberately: `doc/adr/0013` (the mechanism is unchanged —
trashing is still an ordinary reversible edit, only the UI now asks), the
trash screen, `confirmDeleteForever`, `confirmEmptyTrash`, the label trash's
question, and everything in `backend/`. No new dependency.

## Changes

- `frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart` —
  `confirmTrashNote(BuildContext, {required Duration window})`, reusing
  `_confirm`. The library doc comment said the file asks "before a purge";
  it now says the file holds the questions asked before a note leaves, and
  gives the two different reasons the two kinds are asked.
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_trashNote` reads the window, asks, and returns on a `false`. Its doc
  comment argued there was nothing here to confirm; it now says what is
  confirmed, why a reversible action is worth confirming, and why the undo
  survives the dialog.
- `frontend/test/notes/note_editor_screen_test.dart` — the delete helper
  split in two, four new cases.
- `frontend/tool/golden_path_check.py` — `step_delete` goes through the
  dialog; `TRASH_QUESTION` beside `DELETE`.
- `frontend/doc/architecture/editor-screen.md`,
  `frontend/doc/architecture/trash.md` — see Documentation.

## Tests

`fvm flutter test` — 843 tests, all passing. `fvm flutter analyze` clean.
`fvm dart format .` leaves the tree unchanged (240 files, 0 changed).

The existing helper `deleteFromTheList` was **split** rather than given a
flag: `chooseDeleteFromTheList` stops at the sheet's Delete, and
`deleteFromTheList` carries on through the question. The three cases that
were already in the group keep the second and go on proving what they proved.

The split is what the plan's third risk asks for. On a note this device may
not write, the sheet's Delete is disabled and no dialog ever opens, so a
helper that insisted on confirming would have failed
`'a note this device may not write cannot be deleted'` for the wrong reason;
it now tolerates the dialog's absence, which in that test is itself the
assertion that the read-only path never reaches the question.

Four new cases, in `group('delete, which is the one action that ends the
screen')`:

1. *asks before it trashes, naming the account's window* — the title, the
   full body ending `after 7 days.`, and `trashedAt` still null while the
   question stands.
2. *cancelling leaves the note alone and the editor open* — both assertions,
   because "not trashed" and "still on the screen" can fail separately.
3. *dismissing the question is a no* — `tapAt(Offset(5, 5))` on the barrier.
4. *a longer window is the one the question names* — `setTrashWindow(30
   days)` before opening, and the body says 30. This is the case that would
   fail on a hard-coded seven; (1) alone would not.

**Run against the unpatched screen the group comes back `+3 -4`**: the four
new cases fail and the three that were already there pass. That is both
halves of the check — that the new tests can fail for this bug, and that the
split helper left the old ones proving what they proved.

The dialog's confirm finder is scoped with
`find.descendant(of: find.byType(AlertDialog), ...)`, because the sheet row
and the dialog action both read `Delete`. They are never on screen together
— the sheet pops before `onDelete` runs — but a `pumpAndSettle` landing
mid-transition would make a bare `find.text('Delete')` flaky.

`trash_confirmations.dart` has no test of its own: it is driven through the
editor, which is the boundary a user meets.

**`tool/golden_path_check.py` was not run** — it needs a connected device and
a running backend, and this change was made with neither. It was updated in
the same pass regardless, which is the point of the plan's second risk:
nothing goes red when that script goes stale. `step_delete` now waits for
`TRASH_QUESTION` between the two taps. The second `tap_labelled(device,
DELETE)` needs no disambiguation there — on a device the sheet is gone by the
time the dialog is up, so only one node ever publishes that name — but it
does need something to wait for, and the title is it. **This is the one
acceptance criterion taken on argument rather than observation**, and a
reviewer with a device should walk it.

## Documentation Updates

- `frontend/doc/architecture/editor-screen.md` — "Nothing asks for
  confirmation and nothing waits for the server" was half wrong. The second
  half stays where it is; the first is replaced by a paragraph on why a
  reversible action is confirmed at all, where the window comes from, and why
  the undo and the dialog both exist.
- `frontend/doc/architecture/trash.md` — the window is now stated in two
  places and neither knows a seven. The clause names the second one and says
  why it reads `current` where the banner watches the stream.

## Follow-up

None. No open question was left by the work, and nothing was deferred.

The one thing a reviewer should decide rather than take from here is whether
the golden path holds on a device, since it is the single criterion this run
could not observe.
