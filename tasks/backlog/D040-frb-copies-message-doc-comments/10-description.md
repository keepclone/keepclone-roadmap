# Say in the bindings page that a doc comment in messages.rs is copied into the Dart, so editing one is a regeneration

# Abstract

A doc comment on a type in `application/messages.rs` reaches the
committed Dart word for word, so changing one is a regeneration; the
bindings page does not say so, and each task near the vocabulary
finds it out again.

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

# Goal

A developer about to edit a doc comment in `messages.rs` learns from
the bindings page that the edit is a regeneration.

# Acceptance Criteria

- `core/doc/architecture/bindings.md` carries a heading stating the
  claim, a `trap:` block binding `core/crates/keepclone-core/src/
  application/messages.rs`, and the prose: which comments are copied
  (every type the generator translates), where they land, and that the
  regeneration gate applies to a doc-only edit.
- The gate line under "What is committed, and why" names
  `messages.rs` beside `api.rs`, or says why it need not.
- `cairn context core/crates/keepclone-core/src/application/messages.rs`
  shows the trap.

# Evidence

- `B085`'s `30-plan.md`, Boundaries; `T048`'s `30-plan.md`,
  Boundaries; `D036`'s `10-description.md`, 2026-09-27
- `core/doc/architecture/bindings.md` at eb105d44
