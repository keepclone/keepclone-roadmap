# Give the editor's answer the checklist's resolved view

# Abstract

The editor answers a note's body in text order alone, so a shell drawing
checklist mode cannot tell which rows the unchecked section holds and
which the checked one, nor what order they read in — and after one drag
the text order is not the checklist's order.

# Context

The operations exist; the answer does not. `Checklist::of` already reads
the view off the lines, and the card's preview uses it:

```yaml
core/crates/keepclone-document/src/model.rs:485   ChecklistItem { line, parent, context }
core/crates/keepclone-document/src/model.rs:501   Checklist { unchecked, checked }
core/crates/keepclone-document/src/model.rs:510   Checklist::of(&[Line])
core/crates/keepclone-core/src/application/messages.rs:1196  Note
core/crates/keepclone-core/src/application/editor.rs:585     note_of
core/crates/keepclone-core/src/application/editor.rs:614     lines_of, text order
```

`Note.lines` is documented as "the body in text order", and `Line`
carries spans, heading, checked and indented — no key, parent, rank or
position. `Note.shows_checkboxes` says the mode is on and nothing says
what the mode draws.

**A shell may not derive it.** A drag writes placements and never text
(`core/doc/architecture/document.md` D11), so after one drag the
checklist's order and the text order differ — the document crate pins
exactly that in
`core/crates/keepclone-document/tests/checklist.rs:116`,
`with_checkboxes_the_checklist_reads_in_rank_order_not_text_order`.
Deriving the sections in Dart would also put a checklist rule in the
shell, which `mobile/doc/architecture/editor.md`'s "Where the rules are
not" forbids by name.

`F114` is blocked on this and must not make the change itself; `F099`
needs the same answer for the web shell. The footprint is `B041`'s
shape, narrower: the message, the committed generated halves, the
golden-path fixture and the two Dart test-support files that build a
`Note` — and no line in `mobile/lib/`, which is `F114`'s. `api.rs` gains
zero lines, because a new message costs nothing there
(`core/doc/architecture/bindings.md`).

`F114`'s preparation also found that no application-layer test checks
`Note`'s order after a `Drag`, so the property this task adds has
nothing pinning it today.

# Goal

The editor's `Note` carries the checklist's resolved view, so a shell
draws the two sections and their order without holding a checklist rule
of its own.

# Acceptance Criteria

- `ChecklistRow { line: u32, parent: Option<u32>, context: bool }` in
  `application/messages.rs`, and `unchecked_rows` and `checked_rows`,
  both `Vec<ChecklistRow>`, on `Note` — the unchecked section and the
  checked one, each in checklist order, each row naming its line in text
  order.
- Both are empty while `shows_checkboxes` is false, and filled from
  `Checklist::of` in `note_of` while it is true. The conversion lives in
  `application/editor.rs`: `messages.rs` imports no document type.
- The answer is plain data — three scalars, no handle and no id — so the
  web shell could consume it unchanged (`U010`, `F099`).
- `core/bindings/flutter/src/api.rs` gains no line and no enum is added,
  so the attribute stubs stay as they are; the committed generated
  halves, the golden-path fixture and the Dart decoder that replays it
  carry the new fields.
- An application-layer test pins `Note`'s sections after a `Drag`: the
  checklist rows read in the new order while `lines` still reads in text
  order.
- `mobile/lib/**` names neither field: this task answers, `F114` draws.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; regenerating the bindings moves
  nothing and binds no type to two definitions;
  `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F114`'s `30-plan.md`, section *Blocked on one core change* — where
  this was found and why it is a task of its own
- `core/crates/keepclone-document/src/model.rs:485-548` —
  `ChecklistItem`, `Checklist` and `Checklist::of`
- `core/crates/keepclone-core/src/application/editor.rs:585-624` —
  `note_of` and `lines_of`, text order
- `core/crates/keepclone-core/src/application/messages.rs:1196-1217` —
  `Note`, whose `lines` is the body in text order
- `core/crates/keepclone-document/tests/checklist.rs:116` — the order
  the text does not carry
- `core/doc/architecture/document.md` D11 — a drag writes placements
- `B041` — the same footprint, run alone
