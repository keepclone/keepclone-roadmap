# Answer which labels a note carries by id

# Abstract

`Card.labels` and `Note.labels` carry label names and no command answers
a note's label ids, so the list's label sheet cannot say which labels a
selection has all, some or none of without comparing names in Dart.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs
  Card.labels: Vec<String>   names, resolved through the alias chain
  Note.labels: Vec<String>   the same
  Labels -> Label { id, name, trashed }
  no Command answers a note's label ids
core/crates/keepclone-core/src/application.rs
  resolve_carried, names_of: the alias rule, asked per projection
mobile/lib/notes/list/widgets/label_sheet.dart
  built and tested in F118, its coverage keyed by label id, and not
  offered because nothing fills it
```

On the notes list, a person selects a few notes and opens the label
sheet from the batch bar: Keep lists every label with a checkbox, ticked
where every selected note has it, indeterminate where only some do,
empty otherwise. `F118` built that sheet and could not offer it: the
only per-note label answer is names, and matching `Card.labels` against
`Label.name` in Dart is the comparison `ADR-0038` r4 forbids — rule
state is the core's, and a merged or renamed label is exactly where a
name match and the core's alias chain part.

The old client computed the same three states in the screen:
`frontend/lib/notes/presentation/labels/labels_screen.dart`
(`_readNoteLabels` re-reads every selected note's raw ids, `_carriedBy`
counts the notes whose ids resolve to the label through `LabelIndex`).
That is the rule this task moves into the core.

Decided here — the shape (three options were weighed):

| | option | for | against |
| --- | --- | --- | --- |
| A | `label_ids` on `Card` beside `labels` | no new command; the ids arrive with the window | `ADR-0031`: "a field neither shell draws is a field the core should not carry" — nothing draws an id. Every card of every open view carries it and `moved_range` compares it; a selected note scrolled out of the window leaves the shell holding no card for it; the tri-state is still counted in each shell, twice once `F099` lands |
| B | a per-note read, `NoteLabels { note_id } -> { label_ids }` | small; one note's answer is a plain fact | n round trips per sheet, plus `Labels` for the names — two snapshots a pull can land between; each shell still counts all/some/none and drops trashed labels |
| C | **a read over a set of notes that answers the sheet**: `LabelsCarried { note_ids } -> LabelsCarried { labels: [CarriedLabel { id, name, coverage }] }`, `coverage` one of `All`, `Some`, `None` | the core owns the rule and the web client consumes it unchanged; one round trip gives the names and the marks from one read; no field on `Card`, no diff cost; one note is a set of one, so the editor's future label screen asks the same thing | a message whose answer is one screen's state; a new read to name and document |

**C is taken.** It is what `ADR-0038` r4 describes — the core answers the
state a screen draws — and it is the only one where neither shell holds
the rule. It is a *read*: it writes nothing, raises no event, and
reports no partial outcome.

How this relates to `T061` ("one command for a set of notes"): `T061` is
about *writes* over a set, and what a refusal part-way through means.
This read decides none of that, and `B068`'s boundary against a set
command is a boundary on `B068`'s own write. What the two share is the
argument's spelling, `note_ids: Vec<String>`, which `T061` should reuse.
Until `T061` lands, `F129` adds and removes per note.

This changes a message, so the bindings regenerate: it runs alone in
the runs-alone slot, after `B068` and `F125`, and before `F129`, which
wires the sheet.

# Goal

A shell asks the core, for a set of notes, which labels they carry all,
some or none of — by id, through the same alias chain the cards use —
and draws the answer without comparing, counting or filtering labels
itself.

# Acceptance Criteria

- `Command::LabelsCarried { note_ids }` answers `Reply::LabelsCarried`
  listing every active label, in the order `Labels` answers them, each
  with its id, name and coverage over the named notes. Trashed, merged
  and purged labels are not listed.
- A label is `All` when every named note on the device carries it,
  `Some` when at least one but not all do, `None` otherwise.
- A note carrying a label under a merged id counts for the surviving
  label, once, even when it carries both ids; the losing id is in no
  entry (`B051` is the removal side).
- A named note this device does not hold is left out of the count; an
  empty set answers every label `None`.
- It is a read: nothing is written and no event is raised, and it is
  routed like `Labels` in every phase.
- The bindings are regenerated in the same change; the shell's
  hand-written `LabelCoverage` gives way to the generated one, and
  `mobile/` compiles and its tests pass unchanged otherwise.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; `cd mobile && fvm flutter
  analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s `40-log.md`, "Escalated: the label sheet has no answer to
  seed it from", and its `50-result.md` follow-up
- `core/crates/keepclone-core/src/application/messages.rs` — `Card`,
  `Note`, `Label`
- `doc/adr/0031-a-card-from-the-core-a-layout-per-shell.md`, "What a
  change to the card's shape obliges"
- `mobile/lib/notes/list/widgets/label_sheet.dart`
- `frontend/lib/notes/presentation/labels/labels_screen.dart` —
  `_readNoteLabels`, `_carriedBy`
