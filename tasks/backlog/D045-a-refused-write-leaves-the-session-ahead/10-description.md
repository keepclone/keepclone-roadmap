# Say that a write the core refused leaves the open note ahead of its row

# Abstract

`Account::edit_note` runs an operation on the open session and only
then writes the row. When the write fails, the session keeps what the
operation did: the note reads (from the session) as holding it, the
next write that succeeds stores it with its own change, and a close
drops it. No core doc says so; the one sentence nearby — "A refused
write command moved nothing" — reads as if it could not happen. Anyone
changing the edit path, or a shell deciding what a refusal means
(`B156`), has to rediscover it from the code. A trap on
`account/notes.rs` is where it belongs.

# Context

Found in `B156`'s preparation, 2026-09-27; read at b79caf1f.

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  390-414  edit_note: run_on_session (the session takes the operation),
           then engine.write_note(...)?; an Err returns with the
           session already moved
  297-302  note: an open note is read from its session, not its row
  344-348  close_note: the session is dropped; what only it held goes
core/doc/architecture/application-api.md:~552-555
  "A refused write command moved nothing, so it reprojects nothing and
  raises nothing" - true of what it reprojects; untrue of the session,
  which moved
core/doc/architecture/sync.md:479 "A local edit's import never waits,
  and is refused if it does" (B050): one of the refusals that reach
  this path; it says the transaction rolls back, not that the session
  stays ahead
cairn context account/notes.rs: seven traps, none on this
```

What it means, stated once for the next reader:

- a read after a refused write answers text the row does not hold;
- the next successful write stores the refused change with its own, so
  a refused keystroke is not lost if another follows and succeeds;
- a close, a `Start` or a fork reset drops it for good;
- an undo step was taken on the session for a change the row never got.

The shell's answer to this (lock, say it) is `B156`'s; whether the core
should instead roll the session back on a failed write is not this
task's either — if the reader of this trap thinks it should, that is a
new task.

# Goal

The core's docs say, where the edit path is documented and bound to
`account/notes.rs`, that a refused write leaves the open session ahead
of its row, and what follows from it; no sentence says a refused write
moved nothing without saying of what.

# Acceptance Criteria

- A heading stating the claim, a `trap:` block binding
  `core/crates/keepclone-core/src/account/notes.rs` (and the mobile
  editor's refusal path if `B156` has landed), then the prose, on the
  page that already documents the edit path; `cairn context
  core/crates/keepclone-core/src/account/notes.rs` lists it.
- `application-api.md`'s "A refused write command moved nothing"
  sentence is true as written (it says it reprojects nothing, or names
  the exception).
- The trap validates against `doc/architecture/traps/schema.yml`.

# Evidence

- `core/crates/keepclone-core/src/account/notes.rs:297-302, 344-348,
  390-414`, `core/doc/architecture/application-api.md:~552-555`,
  `core/doc/architecture/sync.md:479` at b79caf1f
- `B156`'s description, "The path, at 8c044ab8" — the same reading from
  the shell's side
- `B156`'s preparation, 2026-09-27
