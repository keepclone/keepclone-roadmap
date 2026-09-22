# Take the checkpoint off the thread a keystroke waits on

# Abstract

The storage crate has one connection, so emptying the log at the end of
a pass and resealing a forking pull's pictures both stand in front of
the next keystroke.

# Context

```yaml
core/crates/keepclone-storage/src/lib.rs:33-34
  struct Storage { connection: Connection } - one, for the whole crate
core/crates/keepclone-storage/src/lib.rs:150-161
  checkpoint(), called at the end of every sync pass (T024)
core/doc/architecture/attachments.md:410-415
  a forking pull's re-seal costs about 87 ms per picture
core/doc/architecture/attachments.md:417-433
  "The core has one synchronous connection, so everything queued behind
  that transaction waits - a keystroke's write included", and the fix
  it names: "a second connection for reads, inside keepclone-storage
  ... a reader under WAL does not wait on a writer"
```

`T024` measured the checkpoint: 6.5 to 32 ms, once a pass. That is a
frame or two every five seconds, against the 14 ms every keystroke paid
before it, so it was accepted. The picture case is the one that hurts —
a fork carrying several pictures holds the connection for a third of a
second while somebody is typing.

The write-ahead log is now in force, which is the half that was
missing: under it a reader does not wait on a writer, so the fix
`attachments.md` names is available.

# Goal

A keystroke does not wait for work that is not its own.

# Acceptance Criteria

- Reads go through a connection of their own inside
  `keepclone-storage`, and a write in flight does not block them.
- What this means on wasm, where the OPFS pool runs under exclusive
  locking, is established before the change lands — and if a second
  connection is impossible there, the page says so.
- The measurement is re-run: a keystroke during a checkpoint, and
  during a multi-picture fork.
- `core/doc/architecture/storage.md` and `attachments.md` say what is
  true afterwards.
- `cd core && cargo test` and the browser check are clean.

# Evidence

- `T024`'s `50-result.md` Follow-up — the checkpoint runs on the
  editor's thread, and a second read connection is what moves it
- `core/crates/keepclone-storage/src/lib.rs:33-34`, `:150-161`
- `core/doc/architecture/attachments.md:410-433`
- `ADR-0016`'s 2026-09-21 revision — what the checkpoint is for
