# Result — B118

## Commit

Branch `fix/B118-reopened-note-keeps-its-slowdown`, one commit on
4c15ab2 (the tip is in the hand-back).

```text
fix(notes): open a note for editing, so a reopened one types as fast

A note closed and opened again typed slower for every keystroke its
row held: Loro keeps each imported delta as a piece of body text of
its own, so the store's copy wrote a piece per keystroke into the row,
and a session decoded from that row walked all of them on every edit
and every read. The session, and the store's copy once a merge
applied, now take the row's changes in by one import of updates (a
compacted row over its state at its own root), which holds typing in
few pieces. The row, its history to the horizon and every other
reader are unchanged.

Closes B118
```

## Summary

The term is not the history's amount but the form the body text is
held in. Loro keeps every imported delta as a piece of its own, in any
document; a snapshot encodes the pieces and `from_local` decodes them
all again. The store's kept copy takes one delta per keystroke, so the
row it writes holds a piece per keystroke, and after 1,600 keystrokes
in four sessions a session opened from it holds 1,611 pieces where the
same history typed in one session holds 12. Its edit reads the whole
body and its reads walk it: on Loro the session's edit grew 0.30
µs/ks, `to_delta` 0.09, the newline keys 0.03, while the change blocks
(`export_delta`) and the DAG (`updated_at`) stayed flat.

`LoroDocument::for_editing` opens a decoded row as a blank document on
the same peer that takes the row's changes in by one import of
updates, with the undo stack after the last import; a compacted row
first imports its state at its shallow root. A watch on the decoded
document moves to the new one and reports nothing of the open.
`Account::open_session` (open and a fork's reset) uses it, and
`merge_edit` for a copy it decoded of an open record, after the merge
applied. The copy still grows a piece per keystroke within a session
(imports fragment in any form, round 2's correction), but starts each
session from few, so the row carries the current session's pieces only.

Where to look: `for_editing` and `state_at_shallow_root` in
`loro/document.rs`, `merge_edit` and `Kept::held_as` in `engine.rs`.

## Changes

```yaml
core/crates/keepclone-document/src/loro/document.rs:
  for_editing (full and shallow rows; refuses a row whose updates would
  park as pending; takes the watch off before the checkout and puts it
  on the answer), state_at_shallow_root (checkout to the root, then the
  state-only export), body_pieces (the figure the tests read),
  handed_to (the stamp, token counter and sink carry-over
  reopened_as_self already did, shared)
core/crates/keepclone-core/src/account/notes.rs:
  open_session takes a stored row in for editing and is fallible;
  hold_session holds a document as given (create_note's new note); the
  reset path drops its reset only once the session opened; a unit test
  of the session's pieces over a fragmented row
core/crates/keepclone-sync/src/engine.rs:
  merge_edit: a copy it decoded is taken in for editing after the
  applied check (Kept::held_as), counted in
  KeptDocuments::opened_for_editing; take, keep and the early return
  unchanged; unit tests of the copy's pieces and of a write that
  applies nothing
core/crates/keepclone-sync/src/records.rs:
  RecordDocument::for_editing, the note arm's; a map comes back as it is
core/crates/keepclone-document/tests/reopened_for_editing.rs (new):
  T2 (the pieces), T4/T5 (a compacted row: value, version, root,
  updated_at, a delta from inside the horizon merges, one from behind
  the root is refused), T6 (undo over a reopened checklist, full and
  compacted with a change after its root), the watch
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
cargo test:  all green. Against the branch point: keepclone-core lib
             16 -> 17, account_sync 19 -> 20, keystroke_over_a_session
             2 passed / 4 ignored -> 2 / 6, reopened_for_editing 8 new,
             keepclone-sync lib 4 -> 7; every other binary unchanged
release measurement (round 2, once, load 5.9 -> 2.8): C Edit slope
             0.015 us/ks, ratio 1.00, Note read 1.01; H 0.084, 1.03,
             1.01; reopen at N = 1200: C 1687 us (2568 before), H 4472
             (3491 before); T1 0.91. Round 1's three runs are in the log
mutations:   every entry's mutation turned its test red (log, both
             rounds); T1 was red at the branch point (1.93 in debug) and
             is ignored under V5's rule (30-40 s in debug), T2 and the
             notes.rs unit test carrying the gate
gate greps:  open_session calls for_editing (notes.rs:581); messages.rs,
             bindings, keepclone-storage, mobile, frontend: no diff from
             4c15ab2; horizon.rs, compact.rs, document.rs (the traits):
             no diff; compact_change_store: nothing; cairn context lists
             the trap
device:      none (V8)
```

## Documentation

The trap and the sync-surface rows in `core/doc/architecture/document.md`,
the kept-copy paragraph in `sync.md`, the `OpenNote` line in
`application-api.md`, the toolbox row. Left alone: ADRs (no decision
moved; the row and the horizon are ADR-0040's as before), and the
application-api figures for a decode of the open row, which still hold.

## Findings to file

- **An open note never typed into decodes its row three times per tick**,
  at the branch point and at the tip: `refresh_open_note` writes
  unconditionally, and B117's zero holds only once a keystroke has
  filled the kept copy.
- **`for_editing`'s `Refused` on `OpenNote` maps to `Internal`** (B133's
  lock): a row that cannot be opened for editing reaches the shell as an
  internal error.
- **Arm D's "before" slope of 0.013 was noise**: D measures 0.58 at the
  base and 0.39 at the tip in the reviewer's runs, T085's term (the
  compacted note's per-keystroke shallow export).

## Follow-up

- **The kept copy grows a piece a keystroke within a session** in any
  form (Loro fragments every import): arm A's residual, the copy's
  whole-snapshot export, is that growth. T085's term; no new task.
- **The compacted reopen costs more early** (3.4-4.1 ms at 400
  keystrokes held against 1.5 ms): the checkout to the root and two
  imports. Its linear cost is U017's question; no new task.
- **Every other reader still decodes a fragmented row** where passes
  merged remote deltas; a reader that decodes a row per keystroke
  (T027, T040's constant) pays per piece. Worth a line in T027 when it
  is prepared; not filed.
- Memory of the parsed form was not measured by this task; the
  reviewer found it fine.
