# Let the app recognise storage that cannot keep a write-ahead log

# Abstract

When the device's file system cannot host the database's write-ahead log
(the file it records writes in first), the app receives the general
database error with the reason only in its text. That refusal is not a
bug but a fact of where the app runs, and the one storage failure where
what to tell the person is specific; the app cannot act on it without
parsing a message.

# Context

```yaml
core/crates/keepclone-storage/src/lib.rs:217,242
  JournalModeRefused, raised when the pragma answers anything but wal
core/crates/keepclone-core/src/storage.rs:115-117
  refused @ Inner::JournalModeRefused { .. } =>
  Self::Database(refused.to_string())
core/bindings/flutter/src/api.rs:462-469,480-494
  CoreStorageErrorKind { Database, SchemaAhead, Closed }, and the fold
  that sends this one to Database
```

`T024` chose the fold deliberately: giving the refusal a kind means
`api.rs`, `frb_generated.rs` and the generated Dart, which is serial
work through the seam every other unit queues behind.

It matters because the refusal is not a bug in the app: a file system
or a container that cannot host a write-ahead log is a deployment fact,
and it is the one storage failure where what to tell the person is
specific. Today a shell can only print a string, and a string is not
something to branch on.

`B049` is the neighbouring case — a refusal whose reason never reaches
the screen at all.

# Goal

A shell can recognise a refused journal mode without reading a message.

# Acceptance Criteria

- The refusal has its own kind through `api.rs` and both generated
  halves, and the mode it got is still available.
- `core/crates/keepclone-core/src/storage.rs` stops folding it into the
  catch-all.
- A test asserts the kind a shell receives.
- `cd core && cargo test`, the codegen check and
  `cd mobile && fvm flutter test` are clean.

# Evidence

- `T024`'s `50-result.md` Follow-up — "the lead's call, not taken here"
- `core/crates/keepclone-storage/src/lib.rs:217`, `:242`
- `core/crates/keepclone-core/src/storage.rs:115-117`
- `core/bindings/flutter/src/api.rs:462-494`
- `B049` — the other refusal a person cannot read
