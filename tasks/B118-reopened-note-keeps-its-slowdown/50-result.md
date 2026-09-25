# Result — B118

## Commit

```text
fix(notes): open a note for editing, so a reopened one types as fast

A note closed and opened again typed slower for every keystroke its
row held: a document decoded from a snapshot takes each imported
delta in as a piece of body text it never merges, so the store's copy
wrote one piece per keystroke into the row, and a session decoded
from that row walked all of them on every edit and every read. The
session and the store's copy of an open note now take the row's
changes in as updates (a compacted row over its state at its own
root), which merges typing into few pieces. The row, its history to
the horizon and every other reader are unchanged.

Closes B118
```

## Summary

The term is not the history's amount but the form the body text is
held in: `from_local` leaves Loro's rich-text state in the pieces the
snapshot encodes, and imports into such a document add a piece per
delta. The store's kept copy is decoded that way and takes one delta
per keystroke, so after 1,600 keystrokes the row holds 1,611 pieces and
a session opened from it pays for each (its edit reads the whole body,
its reads walk it). Measured on Loro, the session's edit grew 0.30
µs/ks, `to_delta` 0.09, the newline keys 0.03; the change blocks
(`export_delta`) and the DAG (`updated_at`) were flat, so none of the
plan's H1a/H1b and H1c only in this precise sense.

`LoroDocument::for_editing` opens a decoded row as a blank document on
the same peer that imports the row's changes as updates, with the undo
stack after the last import; a compacted row first imports its state
at its shallow root. `Account::open_session` (open and a fork's reset)
and `merge_edit`'s decode of an open record's row (the kept-copy rule,
met at 0.109 µs/ks) use it. Arm C now meets the target; the compacted
arm H meets it in two runs of three and misses in the third by what
arm D shows without any reopen (the per-keystroke shallow export,
T085). Where to look: `for_editing` and `state_at_shallow_root` in
`loro/document.rs`, `Kept::held_as` in `engine.rs`.

## Changes

```yaml
core/crates/keepclone-document/src/loro/document.rs:
  for_editing (full and shallow rows, refuses a row whose updates would
  park as pending), state_at_shallow_root (checkout to the root, then
  the state-only export), body_pieces (the figure the pin reads),
  handed_to (the stamp, token counter and watch carry-over
  reopened_as_self already did, shared)
core/crates/keepclone-core/src/account/notes.rs:
  open_session takes a stored row in for editing and is fallible;
  hold_session holds a document as given (create_note's new note); the
  reset path drops its reset only once the session opened
core/crates/keepclone-sync/src/engine.rs:
  Kept::held_as: a merge that decodes a record a shell holds open takes
  it in for editing; take, keep and the early return unchanged
core/crates/keepclone-sync/src/records.rs:
  RecordDocument::for_editing, the note arm's; a map comes back as it is
core/crates/keepclone-document/tests/reopened_for_editing.rs (new):
  T2 (the pieces), T4/T5 (a compacted row: value, version, root,
  updated_at, a delta from inside the horizon merges, one from behind
  the root is refused), T6 (undo over a reopened checklist, full and
  compacted)
core/crates/keepclone-core/tests/account_sync.rs:
  T3 a_reopened_note_merges_an_edit_written_before_the_reopen
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  T1 guard (ignored, see Tests); arm H; the account arms with a reopen
  and the reopen/first-edit timings; the Loro split of a reopened
  session with the body pieces (where_a_reopened_session_spends_a_keystroke)
core/doc/architecture/document.md:
  the trap "A note reopened for editing takes its history in as
  updates"; the sync-surface table's from_local and for_editing rows;
  the undo trap names for_editing
core/doc/architecture/sync.md: the kept copy is opened for editing
core/doc/architecture/application-api.md: OpenNote's session, over the
  note opened for editing
doc/toolbox.md: the keystroke_over_a_session row (five measurements,
  nine arms, the ignored guard)
```

## Tests

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test:  all green. Against the baseline: account_sync 19 -> 20,
             keystroke_over_a_session 2 passed / 4 ignored -> 2 / 6,
             reopened_for_editing 7 new; every other binary's counts
             unchanged
release measurement: ran three times (the log has the tables); run 3
             read: C 0.097 us/ks, ratio 1.02, Note read 0.99; H 0.271,
             1.07, 1.01 (D, never reopened, 0.202, 1.07 in that run);
             reopen at N = 1200: C 1838 us (2568 before), H 4750 (3491
             before); T1 in release 0.84
mutations:   every entry's mutation turned its test red (log); T1 was
             red at the branch point (1.93 in debug) and is ignored under
             V5's rule (30-40 s in debug), T2 carrying the gate
gate greps:  open_session calls for_editing (notes.rs:581); messages.rs,
             bindings, keepclone-storage, mobile, frontend: no diff;
             horizon.rs, compact.rs, document.rs (the traits): no diff;
             compact_change_store: nothing; cairn context lists the trap
device:      none (V8)
```

## Documentation

The trap and the sync-surface rows in `core/doc/architecture/document.md`,
the kept-copy paragraph in `sync.md`, the `OpenNote` line in
`application-api.md`, the toolbox row. Left alone: ADRs (no decision
moved; the row and the horizon are ADR-0040's as before), and the
application-api figures for a decode of the open row, which still hold.

## Follow-up

- **H's residual** is arm D's term, the compacted note's per-keystroke
  shallow export: already T085 (F3). No new task.
- **The compacted reopen costs more early** (3.5 ms at 400 keystrokes
  held against 1.5 ms): the checkout to the root and two imports. Its
  linear cost is U017's question (F1); no new task.
- **Every other reader still decodes a fragmented row where another
  device's deltas were merged by a pass** (a pass's import of a remote
  delta goes through a reader's decode). A session and the kept copy
  no longer care; a reader that decodes a row per keystroke (T027,
  T040's constant) pays per piece. Worth a line in T027 when it is
  prepared; not filed.
- Memory of the parsed form was not measured.
