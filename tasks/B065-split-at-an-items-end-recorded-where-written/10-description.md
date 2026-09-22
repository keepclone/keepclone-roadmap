# Record a split at an item's end where the core wrote it, so what follows is not pushed into the next item

# Abstract

With checkboxes shown, a split at the end of an item writes its newline
one position later than the operation says, the view log does not
recognise it as its own, and every later operation named against the
old view is anchored forward into the next item — so pasting `x\ny` at
the end of `Milk` gives `Milkx`, an empty item and `yNext`.

# Context

From the person's side, in the editor with checkboxes shown, over the
items `Milk` and `Next`:

```yaml
paste "x", newline, "y" at the end of Milk:
  expected: Milkx / y / Next
  got:      Milkx / (empty item) / yNext
the keyboard commits a newline together with text:  the same
type on the new row right after a return read from the text path:
  the character lands one position into the next item
how often: every time, and it stays wrong after the note is read back
```

Deterministic data misplacement on a common gesture — a paste, or a
return on a keyboard that commits text with it.

The diagnosis, from `F114`'s review:

```yaml
keepclone-document/src/editor/lines.rs:68-80, split():
  at an item's end with checkboxes shown, the "\n" is inserted at
  body.end(line) + 1 - one past the at the operation named
keepclone-core/src/application/view_log.rs:299-308, written_by():
  SplitLine { at } is recorded as steps(at, Insert(1))
keepclone-core/src/application/editor.rs:368-389 and :482, account_for
and Written::matches:
  the document's reported change is [Retain(at + 1), Insert(1)], which
  does not match the record, so the split is absorbed as an unseen
  change rather than rebased as the shell's own
and then:
  every later operation named against the old view at or past at + 1
  is anchored Forward - into the start of the next item
```

No message changes, so the bindings do not regenerate; this is Rust
only. `mobile/doc/architecture/editor.md` on `F114`'s branch carries a
trap for this on the shell's side, which goes when this lands.

# Goal

A split at an item's end is recorded where the core wrote it, and text
that follows it in the same view lands on the new item.

# Acceptance Criteria

- The recorded write for `SplitLine { at }` agrees with what the
  document wrote, and the split matches its own record. The document
  keeps writing the `\n` after the item's own (a line attribute lives
  on its `\n`); the facade's record accepts that position
  (`30-plan.md`, fork 1).
- An application editor test pastes `x\ny` at the end of an item under
  one view and reads back three items: `Milkx`, `y`, `Next`.
- A test types on the new row right after a split, under the same
  view, and the character lands on the new row.
- A test that a split at an item's end matches its own record (no
  unseen change is absorbed for it).
- A test that text another device put, unseen, at the start of the
  next item stays on it when the person returns at the item's end and
  types on the new row.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; the live editor tests pass.
- The shell-side trap in `mobile/doc/architecture/editor.md` is removed,
  or its removal is handed to whichever lands second of this and `F114`.

# Evidence

- `F114`'s review — the reproduction and the trace
- `core/crates/keepclone-document/src/editor/lines.rs:68-80`
- `core/crates/keepclone-core/src/application/view_log.rs:299-308`
- `core/crates/keepclone-core/src/application/editor.rs:368-389`, `:482`
