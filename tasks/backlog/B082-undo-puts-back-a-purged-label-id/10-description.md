# Undo can put a purged label's id back onto a note

# Abstract

The person takes a label off an open note, then the label is purged,
here or on another device. Undoing that step re-inserts the purged id.

# Context

```yaml
core/crates/keepclone-document/src/session.rs:
  :414        remove_label: one undo step of the person's own
  :451-462    undo / redo, over Loro's UndoManager
core/crates/keepclone-core/src/account/labels.rs:
  :112-137    purge_label strips every note, open ones via the session
```

Loro's undo of a map delete re-inserts the key, whatever removed it
since. `names_of` draws no chip for a purged id, so nothing shows, but
the note carries the id again on every device it syncs to — the reverse
of ADR-0018's strip. A pulled purge exposes an open session alike.

Found preparing `B080` (plan, Risks). `B080` moves the purge's own write
outside undo; this lands after it, on the stack that change leaves.

Open, the shape of the fix:

- A: after an undo or redo, strip ids that resolve to purged, as a
  commit outside undo (`document.md`'s own-write trap).
- B: drop the undo steps touching a purged id when the purge lands.

# Goal

No undo or redo brings a purged label's id back onto a note.

# Acceptance Criteria

- A core test through `Command`, red first: `RemoveLabel` on an open
  note, a purge (local, then pulled), `Undo`: no purged id comes back.
- `document.md` says what undo does across a purge, and why.
- `cargo fmt --check`, clippy `-D warnings`, `cargo test` clean.

# Evidence

`B080`'s plan, Risks; `ADR-0018` "Deleting a label"; `ADR-0039` r9.
