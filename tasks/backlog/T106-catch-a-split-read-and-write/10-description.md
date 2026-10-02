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
`PurgeLabel` and `KeepCopyContent` the same way; whether each has
the same exposure was not mutated.

## Open questions

- The shape: a harness knob that lands the parked page inside a
  command, between its transactions (a test seam in the store or the
  owner), or a structural check that a command's read and write share
  one `checked_write` (a lint or a test over the command's calls).
  Which of the two the core can offer without a production-only seam
  is preparation's.
- Whether the other three commands in `application_checked.rs` get the
  same treatment here (the mutation for each is the proof).

# Goal

Each command that reads before it writes has a test that goes red
when its read and its write are split into two transactions.

# Acceptance Criteria

- `MoveNote`'s probe (`B078`) and its unplaced run (`B085`): the M11
  mutation (the read in one `checked_write`, the write in a second)
  turns a test red; restored, it is green.
- `DeleteForever`, `PurgeLabel` and `KeepCopyContent` are mutated the
  same way, and each goes red, or the result says why one cannot.
- No seam reachable from a shell's command is added for the test.
- `cargo clippy --all-targets -- -D warnings` and `cargo test` in
  `core/` are clean.

# Evidence

- `B085`'s `40-log.md`, the mutation table (M11) and review round 1,
  Findings to file
- `core/crates/keepclone-core/tests/application_checked.rs:1-54`, at
  5bd312a6
- `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md`, r8 and
  "Every guarantee stands on one transaction"
