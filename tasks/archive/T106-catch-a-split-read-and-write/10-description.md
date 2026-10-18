# Catch a command that splits its read and its write across two transactions

# Abstract

ADR-0038 says each command reads and writes in one database transaction,
so what it read cannot change before it writes. For moving a note
nothing tests that: splitting its read from its write leaves every test
green, because the test harness lands incoming sync changes only before
or after a whole command, never between its steps. The claim holds today
only by reading the code.

# Context

Found in `B085`'s review, 2026-09-27 (its `40-log.md`, mutation M11
and Findings to file). `B078`'s neighbour probe rests on the same
claim with the same exposure.

```yaml
the claim:
  doc/adr/0038-one-rust-core-and-a-shell-per-platform.md r8, and "Every guarantee stands on one
    transaction" (358-370): "MoveNote's neighbours after a refusal -
    reads in the transaction that writes"
  B078: the probe that names a missing neighbour
  B085: the unplaced run (unplaced_run), read inside the move's
    checked_write and ranked in the same closure
the harness, at 5bd312a6:
  core/crates/keepclone-core/tests/application_checked.rs
    beside_the_page (33-54): a record pass is started, its first call
    held by not polling it, then the page lands either before the
    whole command (First::Page) or after it (First::Command)
    nothing lands between two transactions of one command
the mutation (B085, M11):
  the probe moved into one checked_write and the placement into a
  second: keepclone-core, 667 tests, all green
```

So the claim holds today by reading the code, and a change that
splits the transaction, which is the easy way to write a new read
before a write, is not caught. The same file tests `DeleteForever`,
`PurgeLabel`, `KeepCopyContent` and `KeepNote` the same way; whether
each has the same exposure was not mutated.

Why no test of behaviour can see it: the owner runs a command to its
end before it applies a page, so nothing lands between two
transactions of one command today. A split is a latent break, shown
only when a later change makes a command wait between its read and
its write (ADR-0038 r8).

Decided in preparation (defaults, open to veto in `30-plan.md`):

- The shape: a count of the transactions the account begins, read by
  tests as `note_rows_decoded` already is. Each command whose check
  runs in a `checked_write` is held to one transaction. No seam, no
  harness knob: landing a page inside a command needs the engine the
  command holds borrowed.
- The scope: every command whose check runs in a `checked_write`
  today — `MoveNote`, `DeleteForever`, `PurgeLabel`,
  `KeepCopyContent`, `KeepNote`, `EmptyTrash` and the due-trash
  sweep. Commands that read in one transaction and write in another
  today stay as they are; the plan lists them.

# Goal

Each command whose check runs in a `checked_write` has a test that
goes red when its read and its write are split into two transactions.

# Acceptance Criteria

- `MoveNote`'s probe (`B078`) and its unplaced run (`B085`): the M11
  mutation (the read in one `checked_write`, the write in a second)
  turns a test red; restored, it is green.
- `DeleteForever`, `PurgeLabel`, `KeepCopyContent`, `KeepNote`,
  `EmptyTrash` and the due-trash sweep are mutated the same way, and
  each goes red, or the result says why one cannot.
- No seam reachable from a shell's command is added for the test;
  `application/messages.rs` and the Flutter binding are unchanged.
- The core's docs say why a test that lands a page beside a command
  cannot see a split, and which test does.
- `cargo clippy --all-targets -- -D warnings` and `cargo test` in
  `core/` are clean.

# Evidence

- `B085`'s `40-log.md`, the mutation table (M11) and review round 1,
  Findings to file
- `core/crates/keepclone-core/tests/application_checked.rs:1-54`, at
  5bd312a6; at 28dcc0ac, `beside_the_page` is lines 33-53
- `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md`, r8 and
  "Every guarantee stands on one transaction"
