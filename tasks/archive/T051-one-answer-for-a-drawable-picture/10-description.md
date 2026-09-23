# Answer what a drawable picture is in one place

# Abstract

`attachment_of` is written twice, in `cards.rs` and `editor.rs`, and
the two spell the is-this-a-picture test differently — so the rule both
functions exist to keep in one place is now in two.

# Context

```yaml
core/crates/keepclone-core/src/application/cards.rs:39-50
  attachment_of, with a named is_image(mime) helper at :49-50
core/crates/keepclone-core/src/application/editor.rs:640-650
  the same function, inlining mime.starts_with("image/") at :646
```

Both set `hash`, `mime`, `is_image`, `width` and `height` the same way;
the bodies differ only in that spelling and in how the argument's type
is named. Each carries a doc comment saying that whether an attachment
is a drawable picture is the core's answer rather than a prefix test a
shell re-invents — which is exactly the drift now living inside the
core: a carve-out for one format added to one copy leaves the other
disagreeing, and the card and the editor then draw the same attachment
differently.

# Goal

One function answers what a drawable picture is, and both callers use
it.

# Acceptance Criteria

- `attachment_of` and its picture test exist once, and `cards.rs` and
  `editor.rs` both call it.
- The answers for a card and for an open note are unchanged, pinned by
  the existing tests.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F116`'s preparation — `attachment_of` duplicated
- `core/crates/keepclone-core/src/application/cards.rs:39-50`
- `core/crates/keepclone-core/src/application/editor.rs:640-650`
