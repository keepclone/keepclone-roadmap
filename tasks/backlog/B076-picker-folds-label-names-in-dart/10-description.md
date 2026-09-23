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
  find_by_name, which create_label and rename_label ask
core/crates/keepclone-core/src/application/labels.rs:44-62
  create_label: Ok(None) -> Refused { LabelNameInUse }
mobile/lib/notes/editor/note_editor_screen.dart:208-213
  _create: createLabel, then attach; nothing catches a refusal
core/doc/architecture/application-api.md:817
  trap "A label name is folded by the document crate, never by
  name_order"
```

The trap says whether two names are one name is the document crate's
to decide, and that "a second fold ... would let a name be refused as a
duplicate by one rule and stored as a new label by the other". It binds
the core's files; the picker is the same mistake one layer out, and
`ADR-0038` r4 puts rule state in the core.

How the two folds part: Dart's `toLowerCase` leaves `ß` alone, the
crate expands it. With "Straße" on file, `#strasse` or `#STRASSE`
offers `Create "strasse"`; the core refuses it; `_create` has no catch,
so the error goes unobserved and the person sees nothing happen. Other
characters whose lower-case mapping differs between Dart and Rust
(Turkish `İ`, final sigma) may part the same way; that is unverified.

Keep offers Create only when no label has the typed name, so an
offer that is then refused is the anomaly, not the offer itself.

Two shapes for the fix, not decided here:

| | shape | for | against |
| --- | --- | --- | --- |
| A | the core answers whether a name is in use — a read, or a field on the `Labels` reply | the offer is right before the tap; one fold | a message changes, so the bindings regenerate and it needs the runs-alone slot |
| B | the picker offers Create whenever the token is not exactly a listed name, and maps `LabelNameInUse` to picking the label that holds it, or to saying so | no core change | Create is shown for a name that is taken; the mapping needs the id the refusal does not carry |

Open: whether `_matches`' substring filter is a fold the core should
own too, or a search the shell may do; the trap is about sameness, not
matching.

# Goal

The `#` picker never offers to create a name the core will refuse as
already in use, or, where it does, the tap still ends on a label on the
note; and no Dart code decides whether two label names are one.

# Acceptance Criteria

- With "Straße" on file, typing `#strasse` either does not offer
  Create or, on tapping it, attaches "Straße"; it never ends with
  nothing happening.
- No code in `mobile/lib` compares label names for sameness; the
  answer comes from the core.
- A refused create in the editor is handled, not left uncaught.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean;
  a widget test covers the `ß` case. If the core changes, `cargo fmt
  --check`, `cargo clippy --all-targets -- -D warnings` and `cargo
  test` are clean too.

# Evidence

- `mobile/lib/notes/editor/widgets/inline_label_picker.dart:33`
- `core/crates/keepclone-document/src/account/labels.rs:385-387`
- `core/doc/architecture/application-api.md`, the trap at line 817
- found while preparing `F128` (2026-09-23)
