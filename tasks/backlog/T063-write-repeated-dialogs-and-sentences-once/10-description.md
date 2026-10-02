# Write the repeated dialogs, error panels, sentences and test fakes once

# Abstract

The mobile app holds several copies of the same yes/no question, two
copies of the panel that says a read failed, the sentence for a core
that does not answer written out at least six times, and, in the tests,
three copies of a fake core that holds an answer back. A fix to one
copy, such as a dialog's wording or the panel's retry, misses the
others, and each new screen copies one again. The copies have already
drifted: deleting a note forever asks a shorter question in the editor
than in the list, whose words say what is lost.

# Context

```yaml
yes/no dialog:
  confirm_trash.dart, confirm_delete_forever.dart,
  confirm_label_delete.dart - the same question shape, three times.
_Trouble:
  two private widgets saying a read failed, one on the list and one
  on F120's screens.
_Withholding:
  three test files each hand-write a fake core that holds an answer
  back, to test what lands after a screen moved on.
```

Added 2026-09-23: the sentences for a refused label create
(`LabelNameEmpty`, `LabelNameInUse`) are written twice, in
`mobile/lib/notes/labels/label_sheet_actions.dart:144-145` and
`mobile/lib/notes/labels/labels_screen.dart:197-199`; one copy belongs
with the others this task shares.

Added 2026-09-24, from `B106`'s and `B101`'s preparation: two more
copies, and the question moved.

```yaml
confirm_trash.dart:
  now mobile/lib/notes/editor/widgets/confirm_trash.dart (B106), called
  by the list and the editor
the editor's delete forever:
  mobile/lib/notes/editor/note_editor_screen.dart _confirmDeleteForever
  (709-731), an inline AlertDialog - title "Delete forever?" only,
  Keep / Delete - where the list asks confirmDeleteForever: the same
  title, "This note is deleted from every device, with its history.
  This cannot be undone.", Cancel / Delete forever
the picture viewer:
  mobile/lib/notes/pictures/attachment_viewer.dart _confirmDeletion
  (149-167), "Delete this image?", Cancel / Delete. B101 adds "This
  cannot be undone." to it and introduces no shared widget, naming
  this task
```

The editor's and the list's delete forever are one act on one note and
should ask one question; the default is the list's words, which say
what is lost. That is the one call site whose words change.

Nothing is wrong for the person; the cost is that a fourth screen
copies one of these again, and a fix to one copy (a dialog's wording,
the trouble widget's retry) misses the others. Shared test fakes belong
in `mobile/test/support/` beside `fake_core_client.dart` (`F110`).

`B048` changes what a refused start shows; if it touches `_Trouble`,
whichever lands second works on the one widget.

Added 2026-09-26: the sentence for a core that does not answer is
written six times, and `B142` adds a seventh wording of the same fact.

```yaml
"The app could not reach its own core. Try again.", at e185e52:
  mobile/lib/sync/sync_words.dart:249                  coreIsGone (public)
  mobile/lib/notes/list/trash_actions.dart:195         _coreIsGone
  mobile/lib/notes/labels/label_sheet_actions.dart:160 _coreIsGone
  mobile/lib/notes/labels/labels_screen.dart:283       _coreIsGone
  mobile/lib/notes/list/notes_list_screen.dart:913     _coreIsGone
  mobile/lib/notes/editor/note_editor_screen.dart:410  _coreIsGone
B142 (ready) adds the editor lock's "The app could not reach its own
  core, so this note cannot be edited." - the same fact, with what it
  means for the note
```

One constant says the fact, and a screen that has to add what it means
for its own thing (the editor's lock) builds on it rather than
re-spelling it. `sync_words.dart` already holds a public one; whether
it stays there or moves beside the other shared pieces is for
preparation. `B153` (the editor's ways out with the core stopped) will
say it too; whichever of it and this lands second uses the one source.

## Widened, 2026-09-27: the auth slice's question, and where the one helper lives

Found in `B063`'s preparation, 2026-09-27 (its plan, veto row V4). The
list above missed the auth slice, which had two more copies, and
`B063` pulls them into one helper of the auth slice's own:

```yaml
at ff4cfbc8:
  mobile/lib/auth/account_screen.dart:215-238  _confirm
  mobile/lib/auth/devices_screen.dart:177-200  _confirm (identical)
B063 (review): both become
  mobile/lib/auth/widgets/confirm_step.dart
    Future<bool> confirmStep(...) - AlertDialog(scrollable: true),
    Cancel / a FilledButton action, dismissal answers no;
  and the connect screen's new "Create a new account?" asks through it.
  B063's plan: "the auth helper is the input T063 then folds"
the reach (mobile/doc/slices/*/meta.yml, at ff4cfbc8):
  auth may_depend_on: core only
  the notes-side dialogs live in the list and editor slices
    (mobile/lib/notes/...), which auth may not reach
  core owns mobile/lib/core/** and mobile/test/support/**
```

So the one yes/no dialog this task makes has to sit where **every**
slice that asks may reach — list, editor, pictures, labels and auth —
and no such place exists: `core` is the seam in front of the Rust core,
not a home for a widget. The shared withholding fake is not affected
(`mobile/test/support/` is already `core`'s, which every slice
reaches).

Open question this adds: **where the shared dialog lives.** A new
slice every other may depend on (a registry entry and a `cairn arch
check` pass), the `core` slice widened to shared widgets, or the auth
slice keeping `confirm_step.dart` and the notes side getting its own
one, with the two shapes kept alike by a test. The default is the new
slice, since it is the only one that leaves one dialog.

# Goal

One dialog, one trouble widget, one withholding fake and one spelling
of the core-gone sentence, each used wherever the copies were.

# Acceptance Criteria

- The confirm dialogs (trash, delete forever, empty trash, label
  delete, the editor's delete forever, the picture viewer's) are one
  widget taking its sentence and its action's name; each call site says
  the same thing as before, except the editor's delete forever, which
  asks the list's question. The auth slice's `confirmStep` (`B063`) is
  folded into it, and the auth screens ask through it with the same
  words; the widget sits where every slice that asks may reach, and
  `cairn arch check` is clean.
- One trouble widget serves both screens.
- "The app could not reach its own core" is spelled once in
  `mobile/lib`; every screen that says it, `B142`'s lock included if
  it has landed, takes it from there, and each says the same words as
  before (`grep -rn "could not reach its own core" mobile/lib` shows
  one definition).
- One withholding fake core in `mobile/test/support/`, used by the
  three tests; no test changes what it asserts.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F120`'s `50-result.md`, Follow-up — the copies
- `mobile/lib/notes/list/widgets/confirm_trash.dart`,
  `mobile/lib/notes/list/notes_list_screen.dart` (`_Trouble`),
  `mobile/test/notes/list/notes_list_selection_test.dart` (`_Withholding`)
- `mobile/test/support/` — `F110`'s shared test support
- `B063`'s `30-plan.md`, veto row V4 and "Waiting for `T063`'s app-wide
  helper", 2026-09-27; `mobile/lib/auth/account_screen.dart:215-238`,
  `devices_screen.dart:177-200` and `mobile/doc/slices/auth/meta.yml`
  at ff4cfbc8
