# Check a label's purge in the same transaction that puts it on a note

# Abstract

Putting a label on a note reads whether the label is purged in one
database transaction and writes the label in a second. ADR-0038 r8
requires a command that reads before it writes to read in the
transaction that writes, and rules out command order as the argument.
Nothing can land between the two today, so no note gets a purged label
yet; a later change that lets a command wait would leave a purged label
on a note, and no device would take it off again.

# Context

Found in `T106`'s review, 2026-10-18 (its `40-log.md`, "Signal"). The
lead judged it a rule ADR-0038 already answers: a task, not an RFC.

```yaml
the rule:
  doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:
    r8 (96-105), and "Every guarantee stands on one transaction"
    (358-363): "A command that reads before it writes ... reads in the
    transaction that writes"; none may be argued from "one command at
    a time"
the code, at d43b7063 (T106's tip):
  core/crates/keepclone-core/src/account/notes.rs:
    set_note_label (802-821): label_ends_at_purge (808) reads the labels
      record in its own transaction; apply_to_note (820) writes the
      label in the next
    its doc comment (792-799, added by T106) says the split is safe
      only because the owner runs a command to its end before it
      applies a page, and that a change letting the command wait has to
      move both into one SyncEngine::checked_write. It names the fix,
      not this task's id
what goes wrong if a page lands between the two:
  the read finds the label not purged; the page purges it and its pull
  strips it from every note; the write then puts the purged id on the
  note. A key written here is on no note a pull brings, so nothing on
  this device takes it off again (the doc comment's own ADR-0018
  argument)
the shape to follow:
  the seven commands T106 holds to one transaction (MoveNote,
  DeleteForever, PurgeLabel, KeepCopyContent, KeepNote, EmptyTrash,
  the due-trash sweep). PurgeLabel's Purging already writes labels
  through an open note's session from inside its checked_write
  (account/labels.rs:147-171)
the test:
  T106's Account::transactions_begun: AddLabel on a closed note begins
  exactly one transaction, as T106's tests assert for the seven
```

Out of scope: `RemoveLabel`'s `carried_label_ids` and the trash-stamp
check every note edit makes (`application/notes.rs`); T106's plan lists
them as read apart, and neither argues a guarantee from command order.

Placement: proposed for v2.1, after `T106`, because a written rule is
broken and `T106` leaves the test that catches it.

# Goal

Putting a label on a note reads whether it is purged in the transaction
that writes it, and a test fails when the two are split again.

# Acceptance Criteria

- `set_note_label` with `carried` reads the purge and writes the label
  in one `SyncEngine::checked_write`, on a closed note and through an
  open note's session alike.
- A test puts a label on a closed note and asserts
  `Account::transactions_begun` moved by exactly one; the split at
  d43b7063 (purge read in one transaction, write in another) turns it
  red.
- Putting on a purged label still writes nothing, and putting on a
  live one still lands, as the existing tests say.
- `set_note_label`'s doc comment states the one-transaction guarantee
  and no longer argues from command order; T106's trap in
  `core/doc/architecture/application-api.md` counts AddLabel among the
  checked commands.
- `cargo clippy --all-targets -- -D warnings` and `cargo test` in
  `core/` are clean.

# Evidence

- `T106`'s `40-log.md`, "Review, 2026-10-18", Signal
- `core/crates/keepclone-core/src/account/notes.rs:792-821` at d43b7063
- `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:96-105,
  358-363`
