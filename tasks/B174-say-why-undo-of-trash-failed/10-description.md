# Tell the person why undoing a trash failed, instead of "Try again"

# Abstract

After the editor moves a note to the trash, an Undo the core refuses
says "That note could not be restored. Try again." for every reason but
a note deleted for good. On a device the server has just signed out,
the core refuses the Undo because the account has closed, and trying
again never works; the list says "This device is no longer signed in
to the account." for the same state.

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

## Read in the core at 688e613c

A `Restore` is a local write (`write_meta` of `TrashedAt`); it reaches
no server. It can be refused `NoSuchNote` (the note purged),
`NoAccount` (the phase gate once this device is signed out or dropped
by the server), `AccountNotOpen`, or `Internal` (storage, a record
that will not decode). Never `SignedOut` or `AccountFull`: only server
calls raise those. `30-plan.md` names the lines.

## Decided (defaults, open to veto in `30-plan.md`, 2026-10-07)

- The account refusals (`NoAccount`, `AccountNotOpen`, and `SignedOut`
  as the editor's lock groups them) say the list's words, "This device
  is no longer signed in to the account."
- No `AccountFull` arm: a `Restore` cannot meet it.
- Any other refusal says "That note could not be restored. It is still
  in the trash." The Undo cannot be pressed again, so "Try again" names
  nothing to do.

# Goal

An Undo after the editor's trash that the core refuses says why in a
sentence the person can act on, in the list's words where the list
has them.

# Acceptance Criteria

- The refusals a `Restore` can meet are read in the core's
  `application/` and named in the plan, not assumed.
- A `Restore` refused `NoAccount` or `AccountNotOpen` says "This
  device is no longer signed in to the account."; `NoSuchNote` keeps
  "This note was deleted forever."; any other refusal says "That note
  could not be restored. It is still in the trash.", without "Try
  again".
- A widget test per refusal class in `note_editor_screen_test.dart`'s
  notice group, red at the base for `NoAccount`.
- `mobile/doc/architecture/editor.md`'s outcome table for the notice
  says each sentence.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  is green.

# Evidence

- `F148`'s `50-result.md`, "Findings to file", 3: "an Undo refused
  with `SignedOut` says 'That note could not be restored. Try again.',
  which is not something the person can do."
- Read at 2f34edc0: the lines above.
- Re-read at 688e613c, with the core's refusals of a `Restore`
  (preparation, 2026-10-07): the filed `SignedOut` case is answered
  `NoAccount` by the core.
