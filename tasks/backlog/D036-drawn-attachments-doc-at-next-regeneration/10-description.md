# Say a card's and a note's attachments are the drawn list, at the next regeneration

# Abstract

The doc comments on `Card.attachments` and `Note.attachments` in
`messages.rs` still say only "Empty rather than absent on a note
holding no picture". Since `B171` both are the **drawn** list: the
core leaves out a picture the account deleted and this device holds
no bytes for, so a note can name a picture and draw none. The
comments are copied into the generated Dart, so fixing them forces a
bindings regeneration - which is why this rides along with the next
regeneration rather than running alone.

# Context

Found in `B171`'s execution (its `50-result.md`, Findings to file, 4;
"Deliberately left alone: messages.rs docs"). Its Boundaries forbade a
regeneration.

Read at main `77dfd0f6`:

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  1071-1072 Card.attachments: "Empty rather than absent on a note
            holding no picture."
  1488-1489 Note.attachments: the same sentence
mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart:
  the generated copy of both comments
core/doc/architecture/attachments.md:
  "A picture the account deleted is drawn nowhere" and its trap "The
  list a card draws is not the note's list" - the rule the comments
  should point at
doc/toolbox.md:435 the regeneration row
  (cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate)
```

## How it is picked up

**Next regeneration**: whichever task next regenerates the bindings
carries this edit in the same commit and names `D036` in its body;
this task then closes with it. It is tagged `next regeneration` so an
executor about to regenerate finds it with
`grep -rl "next regeneration"` over the store's tasks.

`T031` holds an item of the same kind (the `Status::is_offline`
comment, from `B100`'s review) waiting on the same event; the two can
ride together.

# Goal

A shell developer reading the generated `Card` or `Note` learns that
`attachments` is the list to draw, not the note's own list.

# Acceptance Criteria

- Both comments say the list is what the card or the editor draws:
  empty rather than absent on a note drawing no picture, and leaving
  out a picture the account deleted that this device holds no bytes
  for - naming `core/doc/architecture/attachments.md` for the rule.
- The generated Dart carries the new words (the regeneration of the
  task it rides with).
- That task's gates hold; nothing here changes a type.

# Evidence

- `B171`'s `50-result.md`, Findings to file, 4, and Documentation
- `core/crates/keepclone-core/src/application/messages.rs:1072, 1489`
  at `77dfd0f6`
