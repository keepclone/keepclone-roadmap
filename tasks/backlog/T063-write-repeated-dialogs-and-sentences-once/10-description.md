# Write the repeated dialogs, error panels, sentences and test fakes once

# Abstract

The mobile app holds several copies of the same yes/no question, five
copies of the panel that says a read failed, the sentence for a core
that does not answer written out ten times, and, in the tests, about
twenty hand-written fakes that hold a core's answer back. A fix to one
copy, such as a dialog's wording or the panel's retry, misses the
others, and each new screen copies one again. The copies have already
drifted: deleting a note forever asks a shorter question in the editor
than in the list, whose words say what is lost.

# Context

Nothing is wrong for the person today except the editor's question;
the cost is that a new screen copies one of these again, and a fix to
one copy misses the others.

The inventory, re-read at `68bc4230` (2026-10-09):

```yaml
yes/no question (an AlertDialog, Cancel and one action, dismissal is no):
  notes side, TextButton action:
    lib/notes/editor/widgets/confirm_trash.dart     confirmTrashNotes (B106)
    lib/notes/list/widgets/confirm_delete_forever.dart
                                    confirmDeleteForever, confirmEmptyTrash
    lib/notes/labels/widgets/confirm_label_delete.dart
                                    confirmTrashLabel, confirmPurgeLabel
    lib/notes/editor/note_editor_screen.dart:1040-1054
                                    _confirmDeleteForever's inline dialog:
                                    "Delete forever?" only, Keep / Delete
    lib/notes/pictures/attachment_viewer.dart:181-201  _confirmDeletion
  auth side, FilledButton action:
    lib/auth/widgets/confirm_step.dart   confirmStep (B063), asked by
                                    account_screen (2), devices_screen (2),
                                    connect_screen (1)
    lib/auth/passphrase_screen.dart:124-146  _remove's inline dialog, the
                                    same shape, not scrollable
the panel for a read that failed (sentence, then a Try again button):
  lib/notes/list/notes_list_screen.dart:1091      _Trouble     FilledButton
  lib/notes/labels/labels_screen.dart:338         _Trouble     FilledButton
  lib/notes/editor/note_editor_screen.dart:1095   _CouldNotOpen FilledButton
  lib/auth/devices_screen.dart:376                _CouldNotRead tonal
  lib/auth/passphrase_screen.dart:373             _CouldNotRead tonal
"The app could not reach its own core":
  lib/sync/sync_words.dart:327            coreIsGone (public, sync only)
  lib/notes/list/trash_actions.dart:210   _coreIsGone
  lib/notes/list/notes_list_screen.dart:1005
  lib/notes/labels/label_sheet_actions.dart:167
  lib/notes/labels/labels_screen.dart:283
  lib/notes/editor/note_editor_screen.dart:508
  lib/notes/editor/widgets/say_why_disabled.dart:105, 130, 139, 183
                                    "..., so the note was not deleted." and
                                    three more: the fact, then what it
                                    means for the note (B142, B153)
"This device is no longer signed in to the account.", word for word:
  auth/widgets/refusal_text.dart:33, sync/sync_words.dart:316,
  notes/list/trash_actions.dart:212, notes/list/notes_list_screen.dart:1007,
  notes/editor/note_editor_screen.dart:502 and 1016,
  notes/labels/label_sheet_actions.dart:169, notes/labels/labels_screen.dart:210
the labels' refusals of a create, written twice:
  label_sheet_actions.dart:149-155 (_createRefused) and
  labels_screen.dart:204-212 (_sentenceFor): "A label needs a name.",
  '"<typed>" already exists', "Your labels could not be changed. Try again."
fakes that hold a core's answer until the test lets it go (test/):
  _Withholding, the same class five times: notes/list/notes_list_drag_test,
    trash_view_test, notes_list_label_test, notes_list_selection_test,
    notes/labels/labels_screen_test
  the same idea with another name or more control: _Withholding
    (note_purged_elsewhere_test), _Holding (open_notes_view_test,
    notes_list_new_note_test, open_note_editor_test,
    checklist_editor_test, sync/sync_running_test), _Gate
    (note_editor_screen_test, note_checklist_body_test), _SettingsHeld,
    _HeldSettings, _CreateHeld, _MatchingHeld (2), _HeldReply,
    _HoldingPass, _MintAfter (2)
```

**The editor's delete forever.** The editor and the list delete one
note forever and should ask one question. The list's words say what is
lost, so they win; that is the one question whose words change.

**Where the shared pieces live.** Found in `B063`'s preparation
(2026-09-27): the one question has to sit where every slice that asks
may reach — list, editor, labels, pictures and auth — and `auth` may
reach only `core`, which is the seam in front of the Rust core and no
home for a widget. A new slice that reaches nothing, as `colour` is for
the list and the editor, is the default (`30-plan.md`, veto table).
The core-gone sentence is in `sync`, which the editor and labels may
not reach, so it moves there too.

**The sentence keeps its words here**, "Try again" included. `T062`
named this task as the owner of the shared sentences' wording; this
task makes the wording one constant, and does not change it. Whether a
stopped core should be met with "Try again" is a question of its own
(B153's plan: "Try again" never works on a stopped core).

**Test fakes.** `mobile/CLAUDE.md` keeps fakes in the test file, with
`test/support/fake_core_client.dart` and its harness the one exception;
a decorator that changes only *when* that fake answers is the same
case as the exception (one seam, one fake), and the rule is widened to
say so. The shared one goes in `mobile/test/support/` (`F110`), which
the `core` slice owns and every test may use.

# Goal

One yes/no question, one panel for a read that failed, one spelling of
the core-gone and signed-out sentences, and one fake that holds a
core's answer, each used wherever the copies were.

# Acceptance Criteria

Part A — the app:

- Every yes/no question in the inventory asks through one function,
  which takes its title, its sentence and its action's name. Each says
  the same words as before, except the editor's delete forever, which
  asks the list's question: "Delete forever?", "This note is deleted
  from every device, with its history. This cannot be undone.",
  Cancel / Delete forever. Every one scrolls at a large font, and
  dismissing it is no.
- One panel says a read failed and offers Try again, on the list, the
  labels screen, the editor before its first draw, the devices screen
  and the passphrase screen, each with the same sentence as before.
- "The app could not reach its own core" and "This device is no longer
  signed in to the account." are each spelled once in `mobile/lib`;
  every screen that says either takes it from there with the same
  words as before, the editor's four "…, so …" sentences included.
- The labels' create refusals are spelled once.
- The shared pieces sit in a slice every asking slice may reach, and
  `cairn arch check` and `cairn adr check` are clean.

Part B — the tests:

- One fake in `mobile/test/support/` holds the answers to the commands
  a test picks until the test lets them go; the decorators in the
  inventory that it expresses use it, and any left in its file is
  named in the result with why. No test changes what it asserts.
- `mobile/CLAUDE.md`'s testing rule names it beside the shared fake.

Both:

- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F120`'s `50-result.md`, Follow-up — the first copies
- `B063`'s `30-plan.md`, veto rows V3 and V4, and "Waiting for
  `T063`'s app-wide helper"; `mobile/lib/auth/widgets/confirm_step.dart`
- `B106` (confirm_trash moved into the editor, which the list reaches),
  `B101` (the picture viewer's question), `B142` and `B153` (the
  editor's "…, so …" sentences)
- `T062`'s `30-plan.md`, veto row 5: the shared sentences' wording is
  this task's
- `mobile/doc/slices/*/meta.yml` at `68bc4230`: who may reach whom;
  `mobile/doc/slices/colour/colour.md`, "Why it is a slice of its own"
- `mobile/test/support/` — `F110`'s shared test support
