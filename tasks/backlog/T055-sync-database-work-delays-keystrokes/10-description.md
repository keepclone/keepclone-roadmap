# Stop sync's database work delaying the next keystroke

# Abstract

The core reaches its database through one connection, so two pieces of
sync work make the next keystroke wait: emptying the database's write
log at the end of every sync, and re-encrypting a note's pictures when
sync splits it into a copy. The first costs a frame or two every five
seconds, and the first keystroke after it is 3.6 to 5.1 times as slow as
a steady one; the second holds typing for about a third of a second when
the note carries several pictures.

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

## B117's figures (2026-09-25)

`B117`'s preparation and review split a tick by stage, on the host in
release, on a file-backed database (`B117`'s `40-log.md`, the stage
tables and "The first keystroke's remaining excess is the
checkpoint's"; `50-result.md`, Findings):

```yaml
the pass's wal_checkpoint(TRUNCATE)   7.5 ms at N = 20 notes (7.1-8.2)
                                      13-21 ms at N = 100
the first write after it              pays the log's restart, ~3.5-4 ms
                                      flat (write.txn 3.6-4.1 ms against
                                      0.25-0.5 ms steady)
first keystroke after a tick, N = 1   3.6-5.1x a steady one on a file;
                                      1.0x in memory, where there is no
                                      log (B117's bound was 2x)
```

With `B117` landed (26eabe0), what is left of a tick's cost to the
open note is this term and `T027`'s closed-note decodes. `B117`
rejected switching TRUNCATE to PASSIVE as out of scope, and
`storage.md` says why the checkpoint truncates.

The two halves are not the same kind of cost. The checkpoint holds the
one connection, which a second connection for reads (or a checkpoint
run from it) can move. The log's restart is paid by the next write,
whichever connection runs the checkpoint. That half needs its own
answer: a checkpoint mode that does not reset the log, a restart paid
inside the pass, or a reason to accept it.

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
- The first keystroke after a tick is measured on a file at N = 1, 20
  and 100 with `B117`'s harness (`keystroke_over_a_session`), against
  the steady keystroke. The log's restart is either brought under
  `B117`'s 2x bound or recorded, with the reason, where `storage.md`
  says why the checkpoint truncates.
- `core/doc/architecture/storage.md` and `attachments.md` say what is
  true afterwards.
- `cd core && cargo test` and the browser check are clean.

# Evidence

- `T024`'s `50-result.md` Follow-up — the checkpoint runs on the
  editor's thread, and a second read connection is what moves it
- `core/crates/keepclone-storage/src/lib.rs:33-34`, `:150-161`
- `core/doc/architecture/attachments.md:410-433`
- `ADR-0016`'s 2026-09-21 revision — what the checkpoint is for
- `B117`'s `40-log.md` (preparation's stage split) and `50-result.md`
  (Findings, the review's first-keystroke figures), 2026-09-25 — the
  checkpoint at N = 20 and 100 and the log's restart
