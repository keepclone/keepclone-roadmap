# Tell the person why undoing a trash failed, instead of "Try again"

# Abstract

After the editor moves a note to the trash, an Undo the core refuses
says "That note could not be restored. Try again." for every reason but
a note deleted for good. On a device signed out of the account, trying
again never works, while the list's own Undo and every other screen say
"This device is no longer signed in to the account." for it, and the
account-full sentence when the account is full.

# Context

Found in `F148`'s review (its `50-result.md`, "Findings to file",
item 3).

## At 2f34edc0

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  872-893 _undoTheTrash: NoSuchNote -> sayItWasDeletedForever; any
    other CoreRefused -> 'That note could not be restored. Try again.'
    (886); a throw -> _coreIsGone
  429 _pickerRefused: the same screen already says
    'This device is no longer signed in to the account.' for
    Failure_SignedOut, and the account-full sentence for AccountFull
mobile/lib/notes/list/notes_list_screen.dart:
  496-512 _sentenceForRefused: the list's batch Undo (a Restore per
    note) says _signedOut for SignedOut and _accountFull for
    AccountFull before it counts the rest; 436-440 (a move) and
    443-447 (a new note) the same two first
  915 _signedOut, the same words; also in trash_actions.dart:197,
    label_sheet_actions.dart:162, sync_words.dart:239,
    refusal_text.dart:33
core/crates/keepclone-core/src/application.rs:
  377-379 Restore is a write_meta of TrashedAt; 695-723
    moves_the_account lists Restore, so it meets the account gates
    (which refusals exactly: not yet read)
```

## Keep and the old client

Keep has no signed-out device to compare with: its Undo is not seen
to fail. The shell's own rule is the reference here — every other
refusal it says names the two classes a person can act on
(signed out, account full) before a generic sentence.

## Open question (for preparation)

- The list's sentences (signed-out, account-full, the counted rest),
  or a sentence of the editor's own per class. The list's are the
  default: the notice lands over the list, and one screen saying two
  things for one refusal reads as two apps.

# Goal

An Undo after the editor's trash that the core refuses says why in a
sentence the person can act on, the same as the list's Undo says it
for the same refusal.

# Acceptance Criteria

- The refusals a `Restore` can meet are read in the core's
  `application/` and named in the plan, not assumed.
- A `Restore` refused `SignedOut` says "This device is no longer
  signed in to the account."; one refused `AccountFull` says the
  account-full sentence; `NoSuchNote` keeps "This note was deleted
  forever."; a refusal a person cannot act on keeps a generic
  sentence without "Try again" unless trying again can succeed.
- A widget test per refusal class in `note_editor_screen_test.dart`'s
  notice group, red at the base for `SignedOut`.
- `mobile/doc/architecture/editor.md`'s outcome table for the notice
  says each sentence.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  is green.

# Evidence

- `F148`'s `50-result.md`, "Findings to file", 3: "an Undo refused
  with `SignedOut` says 'That note could not be restored. Try again.',
  which is not something the person can do."
- Read at 2f34edc0: the lines above.
