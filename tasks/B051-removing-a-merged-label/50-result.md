# Result — B051

## Commit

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
open session, one `remove_label` per id the note carries (V5). The set
is `Labels::carried_ids`, factored out of `Labels::purge`, which now
calls it. `AddLabel`, `keep_labels`, the projection's resolution,
`NoteOperation::RemoveLabel` and `purge_label` are unchanged. No
message, value type or generated file changed. V1-V6 taken as written.

## Changes

```yaml
core/crates/keepclone-document/src/account/labels.rs:
  Labels::carried_ids — every id resolving to where an id resolves;
  purge answers it for its target
core/crates/keepclone-core/src/account/labels.rs:
  Account::carried_label_ids (pub(super)) — the account's read of it
core/crates/keepclone-core/src/account/notes.rs:
  NoteWrite::AddLabel { id } and RemoveLabels { ids }; set_note_label
  builds the removal set; `each` runs a removal per id and folds
  whether anything changed
core/crates/keepclone-core/tests/application.rs:
  six tests driven through Command, appended at the end
core/doc/architecture/application-api.md:
  "Taking a label off a note takes off every id it resolves from",
  with a trap binding account/notes.rs and account/labels.rs
```

## Tests

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test:                                green
generated-files diff-stat from d9e5509:    prints nothing
```

Each load-bearing test was seen red; the mutation for each is in
40-log.md. The three merged-id tests fail on d9e5509's code with the
alias id left on the note, which is the bug reproduced.

## Documentation

`application-api.md` gains the claim as a heading and trap, including
the two-undo-steps consequence for an open note carrying both ids
(V5). The command vocabulary's row and `document.md`'s editor-op row
stay true and are left alone.

## Follow-up

None found beyond what the plan already records (F128's rebase adds
the `LabelsCarried` assertion).
