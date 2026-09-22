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
core/crates/keepclone-core/src/account/labels.rs:35-40
  Account::resolve_label exists
core/crates/keepclone-core/src/application.rs:540-553
  and is called only from resolve_carried, at projection time
core/crates/keepclone-core/src/application/views.rs:139-150
  which is what carries() answers from
```

Two labels of the same name merge, leaving one id an alias of the
other. A note that carried the losing id still carries it; the view
resolves it to the winner, so the note shows the surviving label. A
person taking that label off sends the id they were shown — the
winner's — and the note's own set still holds the loser. The next
projection resolves it again and the label is back.

`F118` is the unit that puts label removal on the notes list, and its
plan records the same risk. It is a core rule, so it cannot be worked
around in a shell.

# Goal

Taking a label off a note takes it off, whichever of its ids the note
carries it under.

# Acceptance Criteria

- Removing a label resolves aliases on the write, not only on the
  projection, and clears every id of that label the note carries.
- Adding a label still writes one id, and two notes carrying different
  ids of the same label still read as one label.
- A core test merges two labels, gives a note the losing id, removes
  the label by the surviving id, and asserts the note does not carry it
  after a reprojection.
- `cd core && cargo test` is clean.

# Evidence

- `F118`'s `30-plan.md`, Risks — "removing a merged label may not
  stick... The core resolves alias ids when it projects a view but
  writes the id it was given"
- `core/crates/keepclone-core/src/account/notes.rs:494-505`
- `core/crates/keepclone-core/src/application.rs:336-338`, `:540-553`
- `core/crates/keepclone-core/src/account/labels.rs:35-40`
- `B037` — the other place a merged label's history mattered
