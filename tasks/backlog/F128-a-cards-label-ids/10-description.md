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
mobile/lib/notes/list/widgets/label_sheet.dart
  built and tested in F118, its coverage keyed by label id, and not
  offered because nothing fills it
```

On the notes list, a person selects a few notes and opens the label
sheet from the batch bar: Keep ticks the labels every selected note
has, marks the ones only some have, and leaves the rest empty. `F118`
built that sheet and could not offer it: the only per-note label answer
is names, and matching `Card.labels` against `Label.name` in Dart is the
comparison `ADR-0038`'s division of state forbids — a merged or renamed
label is exactly where a name match and the core's alias chain part.

This changes a message, so the generated bindings regenerate: it runs
alone, in the slot `F125` also takes, and before `F129`, which wires the
sheet.

Open: the ids on `Card` beside the names (every list redraw carries
them), or a read answering the label ids of a set of notes (asked only
when the sheet opens). The second fits "read when the sheet opens",
which `F129` wants anyway.

# Goal

A shell can tell, per selected note, which label ids it carries, as the
core resolves them.

# Acceptance Criteria

- The core answers a note's label ids — on the card, or through a read
  over a set of notes — resolved through the same alias chain as the
  names.
- A label merged into another answers the surviving id, so a sheet
  keyed by id sees one label and not two (`B051` is the removal side).
- The bindings and `FakeCoreClient`'s fixture are regenerated in the
  same change.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; `cd mobile && fvm flutter
  analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s `40-log.md`, "Escalated: the label sheet has no answer to
  seed it from", and its `50-result.md` follow-up
- `core/crates/keepclone-core/src/application/messages.rs` — `Card`,
  `Note`, `Label`
- `mobile/lib/notes/list/widgets/label_sheet.dart`
