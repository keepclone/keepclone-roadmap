# Result — B051

## Commit

Committed on the branch at the lead's instruction, one commit on
9890705 (2bf9507):

```text
fix(labels): take a label off a note whichever of its ids it carries

A note keeps the ids it was given and a merge rewrites none of them,
so a note can carry a label under its alias. RemoveLabel wrote the one
id a shell sends, the survivor's: the alias stayed, and the next
projection resolved the label back onto the card.

Taking a label off resolves on the write, as a purge does: every id
the label is carried under comes off, and the id given with them, in
one write to the note. The set is purge's own, factored out of it.
Adding stays verbatim (ADR-0018).

Closes B051
```

## Summary

`RemoveLabel` resolves its label id on the write: the note loses every
id that resolves to the same label (the survivor's and each alias's,
whatever state the label is in) plus the id given, so an unresolvable
id still comes off. One engine write for a stored note; through an
open session, one undo group (V5, flipped at review), so one undo
brings the label back and one redo takes it off. The set is
`Labels::carried_ids`, factored out of `Labels::purge`, which calls
it; the per-id loop is `editor::remove_labels`, shared with purge's
stored branch. `AddLabel`, `keep_labels`, the projection's resolution,
`NoteOperation::RemoveLabel` and purge's open-session loop are
unchanged. No message, value type or generated file changed.

## Changes

```yaml
core/crates/keepclone-document/src/account/labels.rs:
  Labels::carried_ids — every id resolving to where an id resolves;
  purge answers it for its target
core/crates/keepclone-document/src/editor/text.rs, editor.rs:
  editor::remove_labels — remove_label per id, `changed` folded
core/crates/keepclone-document/src/session.rs:
  Session::remove_labels — the same inside one undo group
core/crates/keepclone-core/src/account/labels.rs:
  Account::carried_label_ids (pub(super)) — the account's read of the
  set; purge's stored branch calls editor::remove_labels
core/crates/keepclone-core/src/account/notes.rs:
  NoteWrite::AddLabel { id } and RemoveLabels { ids }; set_note_label
  builds the removal set
core/crates/keepclone-core/tests/application.rs:
  nine tests driven through Command, appended at the end
core/crates/keepclone-core/tests/account_sync.rs:
  a purge takes an alias off a stored note carrying only it
core/crates/keepclone-document/tests/operations.rs:
  remove_labels over ids a note lacks writes nothing, no undo step
core/doc/architecture/application-api.md:
  "Taking a label off a note takes off every id it resolves from",
  with a trap binding account/notes.rs and account/labels.rs
core/doc/architecture/document.md:
  the set-operation table's remove_labels row
```

## Tests

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test:                                green, after touching the
                                           crypto sources: the shared
                                           target held crypto test
                                           binaries built in another
                                           worktree (40-log.md)
generated-files diff-stat from 9890705:    prints nothing
```

Each load-bearing test was seen red; the mutation for each is in
40-log.md. The three merged-id tests fail on d9e5509's code with the
alias id left on the note, which is the bug reproduced.

## Documentation

`application-api.md` gains the claim as a heading and trap, including
what one undo and one redo do on an open note. `document.md`'s
set-operation table gains `remove_labels`, and its one-commit rule
names it as the exception held in one undo group. The command vocabulary's
row stays true and is left alone.

## Follow-up

None found beyond what the plan already records (F128's rebase adds
the `LabelsCarried` assertion). Purge's open-session removals are still
one undo step per id; the review left that outside B051.
