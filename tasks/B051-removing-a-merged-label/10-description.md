# Remove a label a note carries under a merged id

# Abstract

`RemoveLabel` writes the id it is given and alias resolution happens
only when a view is projected, so taking off a label the note carries
under a merged id leaves the old id behind — and the label comes back
at the next projection.

# Context

```yaml
core/crates/keepclone-core/src/application.rs:336-338
  RemoveLabel -> set_label(&note_id, &label_id, false)
core/crates/keepclone-core/src/application/notes.rs:55-63
core/crates/keepclone-core/src/account/notes.rs:494-505
  NoteWrite::Label { id: label_id.to_owned(), carried } - the id given
  is written verbatim
core/crates/keepclone-core/src/account/labels.rs:37-43
  Account::resolve_label exists
core/crates/keepclone-core/src/application.rs:533-553
  and is called only from resolve_carried, at projection time
core/crates/keepclone-core/src/application/views.rs:139-150
  which is what carries() answers from
core/crates/keepclone-document/src/account/labels.rs:227-259
  Labels::purge already computes "every id a note may carry for this
  label" and Account::purge_label strips all of them - the one write
  path that resolves today
```

Two labels of the same name merge (`keep_labels` in the sync crate,
ADR-0018 "Same-named labels merge by alias, not by rewriting notes"),
leaving one id an alias of the other. A note that carried the losing
id still carries it; the view resolves it to the winner, so the note
shows the surviving label. A person taking that label off sends the id
they were shown — the winner's, the only one `Labels` lists — and the
note's own set still holds the loser. The next projection resolves it
again and the label is back.

`F118` put label removal on the notes list and its plan records the
risk; `F129`'s label sheet over a selection depends on this, and
`F128`'s `LabelsCarried` must read `None` for the label afterwards. It
is a core rule, so it cannot be worked around in a shell.

ADR-0018 stands: notes are not rewritten on a merge and not normalised
on save. Taking a label off is a write the person asked for, so
clearing every id of that label is the user's change, the way a purge
already is.

# Goal

Taking a label off a note takes it off, whichever of its ids the note
carries it under.

# Acceptance Criteria

- `RemoveLabel { note_id, label_id }` resolves `label_id` to its
  surviving label on the write and takes off every id the note carries
  that resolves to it — the survivor's, and any alias's.
- After merging two labels: a note carrying only the losing id, a note
  carrying both, each loses the label when the surviving id is removed;
  the note's own label set holds neither id and its card draws no chip.
- The same holds for a note an editor holds open.
- An id that resolves to nothing is taken off as given, as today.
- `AddLabel` still writes the one id it is given; no note is rewritten
  when labels merge; two notes carrying different ids of one label
  still read as one label.
- No `Command`, `Reply`, `Failure`, `CoreEvent` or value type changes;
  the generated bindings are untouched.
- `cd core && cargo test` is clean.

# Evidence

- `F118`'s `30-plan.md`, Risks — "removing a merged label may not
  stick... The core resolves alias ids when it projects a view but
  writes the id it was given"
- `F129`'s `10-description.md`, "Removing a label under a merged id
  needs B051"
- `core/crates/keepclone-core/src/account/notes.rs:494-505`
- `core/crates/keepclone-core/src/application.rs:336-338`, `:533-553`
- `core/crates/keepclone-document/src/account/labels.rs:227-259`
- ADR-0018, "Same-named labels merge by alias" and "No cleanup-on-write
  hook"
- `B037` — the other place a merged label's history mattered
