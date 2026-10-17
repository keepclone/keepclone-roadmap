# Warn that a doc comment on the core's messages needs a regeneration

# Abstract

The code generator copies the doc comments of the core's message types
(`application/messages.rs`) into the committed Dart code, so changing
one sentence leaves the Dart out of date until the bindings are
regenerated. The bindings page does not say so: a developer can edit a
comment, see every test pass and commit a mismatch that shows up later
as an unrelated diff, and four tasks so far have had to find this out
again.

# Context

Found in `B085`'s preparation, 2026-09-27 (its `30-plan.md`,
Boundaries: "`messages.rs` does not change, doc comments included:
flutter_rust_bridge copies them into the committed Dart
(`mobile/packages/keepclone_core/.../application/messages.dart:391`),
so a sentence there is a regeneration"). The same sentence is in
`T048`'s Boundaries, and `D036` exists because `B171`'s Boundaries
forbade the regeneration a two-line doc fix needed.

```yaml
read at eb105d44:
  core/doc/architecture/bindings.md:
    "What is committed, and why" - both generated halves are tracked;
      "a task that touches api.rs proves regenerating changes nothing"
    "The generator expands the whole crate, not just rust_input" (:176)
      - why messages.rs is reached at all
    nothing on doc comments
  mobile/packages/keepclone_core/lib/src/rust/third_party/
    keepclone_core/application/messages.dart - the copies
```

The gap is a trap in the page's sense: someone who does not know it
edits a comment in `messages.rs`, runs `cargo test` and the Flutter
tests green, and commits a Dart half that no longer matches — which the
next regeneration then shows as an unrelated diff.

```yaml
read at 106ba3cb (frb 2.13.0):
  copied into messages.dart:
    - the /// on a struct, a fieldless enum, a variant, a field
    - a field's /// also into messages.freezed.dart
  not copied:
    - the //! module header and plain // comments
    - the /// above an enum with data (Command, Reply)
  doc/toolbox.md:734: "Run after any edit to `api.rs`" - same gap
```

Decided (preparation, open to veto under the lead): the warning is a
`trap:` block, not a plain heading, because the reader who needs it is
the one editing `messages.rs`, and `cairn context` on that file is what
reaches them. The gate line and the toolbox row name `messages.rs`
rather than explaining why they need not.

# Goal

A developer about to edit a doc comment in `messages.rs` learns from
the bindings page that the edit is a regeneration.

# Acceptance Criteria

- `core/doc/architecture/bindings.md` carries a heading stating the
  claim, a `trap:` block binding `core/crates/keepclone-core/src/
  application/messages.rs`, and the prose: which comments are copied
  (the `///` on the message types, their variants and fields), where
  they land, and that the regeneration gate applies to a doc-only edit.
- The gate line under "What is committed, and why", and the
  regeneration row in `doc/toolbox.md`, name `messages.rs` beside
  `api.rs`.
- `cairn context core/crates/keepclone-core/src/application/messages.rs`
  shows the trap.

# Evidence

- `B085`'s `30-plan.md`, Boundaries; `T048`'s `30-plan.md`,
  Boundaries; `D036`'s `10-description.md`, 2026-09-27
- `core/doc/architecture/bindings.md` at eb105d44
