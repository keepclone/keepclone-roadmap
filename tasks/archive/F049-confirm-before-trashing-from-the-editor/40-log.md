# Execution log — F049

## 2026-08-15 — start

`ready → in-progress`, on branch
`feat/F049-confirm-before-trashing-from-the-editor`. No dependencies to
check: `depends_on` is empty.

Read the plan's two settled decisions and re-checked the facts they rest on
before writing anything:

- `SettingsService.current` is a live snapshot kept by the service's own
  subscription and seeded with `const ClientSettings()`
  (`settings_service.dart:39,56`), so a read taken at the moment of the tap
  always has a `Duration` and never a future. Right accessor for a one-shot
  dialog.
- `SettingsService` is in the tree above the editor in both the app
  (`SettingsModule.providers`) and the tests (`test_harness.dart:255`), so
  `context.read<SettingsService>()` needs no wiring change.
- `_confirm` in `trash_confirmations.dart` already returns `choice ?? false`,
  which is what makes a barrier dismiss a "no" for free — the acceptance
  criterion about tapping outside needs no code of its own.

One thing the plan flags as a risk is real and worth naming before the edit:
the sheet row and the dialog action both read `Delete`. On a device they are
never on screen together, because `showNoteActionsSheet` pops before
`onDelete` runs — but a widget test settling mid-transition could see both,
so the second tap is scoped to the `AlertDialog`.

Next: `confirmTrashNote` in `trash_confirmations.dart`.

## 2026-08-15 — implementation

Followed the plan's checklist in order; nothing in it turned out to be
wrong, so the plan was not revised.

`confirmTrashNote(BuildContext, {required Duration window})` sits beside the
two purge questions and reuses `_confirm`. The library doc comment claimed
the file "asks before a purge", which stopped being the whole truth the
moment a reversible action was asked about too. It now says what the file is
for — the questions asked before a note leaves — and keeps the reason a
purge is confirmed, adding the different reason a trash is.

`_trashNote` reads the window beside the navigator and the messenger, before
the first `await`, and returns on a `false`. Its doc comment argued there was
nothing here to confirm; it now states what is confirmed, why, and why the
undo survives the dialog.

**The one thing the plan left to decide was the delete helper in the tests**,
because of its risk 3: `'a note this device may not write cannot be deleted'`
drives the same helper, and on that note the sheet row is disabled so no
dialog ever opens. Split rather than branched — `chooseDeleteFromTheList`
stops at the sheet's Delete, and `deleteFromTheList` carries on through the
question if one is up. The read-only test keeps the second helper, which is
also the assertion that no dialog opened there; the four new tests use the
first, because what each of them is about is the state the screen is in while
the question stands.

Next: analyze, test, then the golden path and the docs.

## 2026-08-15 — validation

`fvm flutter analyze` — no issues. `fvm flutter test` — 843 passing, none
failing. `fvm dart format .` — no files changed.

The four new cases were then run against the **unpatched** screen — the
change to `note_editor_screen.dart` stashed, everything else in place — to
check they can fail for this bug at all. The group came back `+3 -4`: the
four new ones fail, the three that were already there pass, which is also the
evidence that the split helper left them proving what they proved.

`golden_path_check.py` updated in the same pass, per the plan's risk 2:
`step_delete` waits for `TRASH_QUESTION` and taps `DELETE` again. The second
tap needs no disambiguation on a device even though both controls publish
`Delete` — the sheet pops before the dialog opens, so only one such node is
ever in the tree — but it does need something to wait for, which is what the
title is used as. Not run here: it needs a connected device and a running
backend.

Docs corrected in the same pass: `editor-screen.md` said "Nothing asks for
confirmation and nothing waits for the server" — the second half is still
true and stays, the first is replaced by a paragraph on why a reversible
action is confirmed at all. `trash.md` gained the clause that the window is
now stated in two places and neither knows a seven.

`in-progress → review`.
