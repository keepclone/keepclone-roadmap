# Let the core say whether a typed # name is already a label

# Abstract

The editor's `#` picker decides whether to offer Create by lower-casing
names in Dart, a second fold beside the document crate's; for a name
such as "strasse" with "Straße" on file it offers Create, the core
refuses it as `LabelNameInUse`, and the refusal is dropped.

# Context

```yaml
mobile/lib/notes/editor/widgets/inline_label_picker.dart:32-34
  named = matches.any(label.name.toLowerCase() == token.toLowerCase())
  Create is offered when the token is non-empty and not named
mobile/lib/notes/editor/widgets/inline_label_picker.dart:64-70
  _matches: the rows under it, by lower-cased substring
core/crates/keepclone-document/src/account/labels.rs:384-387
  fold: to_lowercase, then ß -> "ss"; accents kept
core/crates/keepclone-document/src/account/labels.rs:339-348
  find_by_name, which create and rename ask
core/crates/keepclone-core/src/application/labels.rs:44-62
  create_label: Ok(None) -> Refused { LabelNameInUse { name } }
mobile/lib/notes/editor/note_editor_screen.dart:208-213
  _create: createLabel, then attach; nothing catches a refusal
core/doc/architecture/application-api.md:860
  trap "A label name is folded by the document crate, never by
  name_order"
frontend/lib/notes/domain/label_service.dart:75 (read-only reference)
  idForName: an active label's id for a name it answers to, so the
  old client's create-from-picker always ended on a label
```

The trap says whether two names are one name is the document crate's
to decide, and that "a second fold ... would let a name be refused as a
duplicate by one rule and stored as a new label by the other". It binds
the core's files; the picker is the same mistake one layer out, and
`ADR-0038` r4 puts rule state in the core.

How the two folds part: Dart's `toLowerCase` leaves `ß` alone, the
crate expands it. With "Straße" on file, `#strasse` offers
`Create "strasse"`; the core refuses it; `_create` has no catch, so the
error goes unobserved and the person sees nothing happen.

Keep offers Create only when no label has the typed name. The old
client did the same with its own fold, and resolved a typed name to
the label answering to it (`idForName`), so a create never failed.

## Decided in preparation (defaults, open to veto in `30-plan.md`)

- **The shell decides no sameness.** The picker offers Create for any
  non-empty token, as `F129`'s sheet does; the `toLowerCase` check
  goes. `_matches`' substring filter stays: it is a search, not a
  sameness rule, and the trap is about sameness.
- **`LabelNameInUse` carries the id of the label answering to the
  name** (a message change: the core gate, a regeneration, the
  runs-alone slot after `F128`). A Create tap the core refuses as in
  use attaches that label instead, as the old client's `idForName` did.
  Without it, dropping the Dart fold would make the common case —
  `#work` typed with "Work" on file — a refused Create.
- **Every other refusal is said**, in one sentence written in the
  shell, and the `#token` stays in the body.

# Goal

A tap on the `#` picker always ends in a label on the note or a
sentence saying why not; no Dart code decides whether two label names
are one.

# Acceptance Criteria

- With "Work" on file, typing `#work` offers `Create "work"`; tapping
  it puts "Work" on the note and takes `#work` off the body.
- With "Straße" on file, typing `#strasse` and tapping Create sends
  `CreateLabel("strasse")` and ends with "Straße" on the note.
- A create or rename refused as in use answers the id of the label
  holding the name, found by the document crate's fold.
- Any other refusal of a picker tap (create or pick) shows a sentence
  and leaves the `#token` in the body; none is uncaught.
- No `toLowerCase` comparison decides the offer in `mobile/lib`.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` are clean; `cd core && cargo fmt --check`,
  `cargo clippy --all-targets -- -D warnings` and `cargo test` are
  clean; regenerating the binding changes nothing further.

# Evidence

- `mobile/lib/notes/editor/widgets/inline_label_picker.dart:33`
- `core/crates/keepclone-document/src/account/labels.rs:385-387`
- `core/doc/architecture/application-api.md`, the trap at line 860
- `frontend/lib/notes/domain/editor_session.dart:216-224`
  (`addLabelNamed` through `idForName`)
- found while preparing `F128` (2026-09-23)
