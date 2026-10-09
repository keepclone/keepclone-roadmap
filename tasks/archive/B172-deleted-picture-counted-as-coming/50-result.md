# B172 — Result

Branch `fix/B172-deleted-picture-counted-as-coming`, cut from main
12d4cd62; tip e5e25a1f90300740c43dbaa35de3da008f010c19 (fix af321f28, docs e5e25a1f90300740c43dbaa35de3da008f010c19).

## Steps the lead took over

```yaml
status_commands: the lead ran ready and start; this execution ran no
  roady task command, and does not run `roady task review`
commit: committed on the task branch with the lead's permission; the
  log and this result are left uncommitted in the store
reading: the lead's brief named core/CLAUDE.md, attachments.md,
  sync.md, application-api.md and ADR-0032 r2026-10-06 besides the plan
```

## Commit

Committed (af321f28), with the lead's permission:

```text
fix(sync): stop counting a deleted picture as still to come

The sync screen's "N pictures are not on this device yet" counted a
picture the account had deleted and this device never downloaded. It
can never arrive, so the line answering "can I go offline now" said
no with nothing coming, for good once a copy behind the horizon named
it.

The count now leaves out what the card leaves out: an address answered
deleted with no bytes here, taken out of the finished set in one place,
so the index, a note it misses and the open note answer the same rule.
A drawing's download now restates the status with its answer, so a
deletion it learns or bytes it stores move the count at once.

Closes B172
```

plus e5e25a1f90300740c43dbaa35de3da008f010c19 `doc(core): say the picture count leaves a deleted
picture out` for the two architecture pages (B172 named in its body,
no keyword).

## Summary

- `blobs::not_on_device` takes `deleted_not_held` out of the set it
  counts, after the query and the apart-reads. The query, its
  `CROSS JOIN` comment and `read_apart` are as T092 left them.
- `command_arrived`'s `Waiting::Bytes` arm restates the status after
  every answer, after `deletion_learnt`'s events: views, open note,
  status, the fixed order.
- No message, binding, shell or migration change; `fork.rs`,
  `transfer.rs`, `note_index.rs` untouched.

Where to look: `blobs.rs` (two lines and the doc comment),
`calls.rs` (one line and the doc comment), the tests.

## Acceptance Criteria

```yaml
1 learnt deleted, no bytes: not counted, from the answer that learnt it,
  with StatusChanged, and after a restart:
  transfer: a_deleted_picture_is_not_counted_before_the_edit_removing_it_arrives
    drives the pass step by step; every step that moved the count
    raised its own StatusChanged; counts [3, 2, 1, 0]. Base: [3, 2, 1]
  drawing: a_drawing_that_learns_a_picture_deleted_restates_the_count:
    one StatusChanged, last among the events; count 2. Base: 0 events
  restart: a_picture_deleted_on_the_account_is_not_counted_after_a_restart:
    0 from the first status, no blob request. Base: 1
2 not answered deleted stays counted, "not stored yet" included:
  a_picture_not_stored_yet_is_still_counted: a 404 by a pass and by a
  drawing, count 1 after each. Guards what must not change: green on
  base and after; it would fail if the rule took out every row
  without bytes, or every row the account answered anything but bytes
3 every read path: the_status_answers_what_a_walk_of_every_note_answers
  (keepclone-core/tests/attachments.rs) names one deleted-not-held
  address on an indexed note, on the note the index misses and on the
  open note; the walk's reference leaves deleted rows out; count 3 =
  walk. Base: 6 against 3. Mutations, each red (4 against 3): the
  index path counted again (filter applied to the apart-reads only);
  the misses path re-added; the open path re-added
4 the window: the first test above learns the deletion with no edit
  made (the fixture deletes the blob on the fake server), reads the
  count per step in between, then lets the edit removing the picture
  arrive and reads 0 again. Red on base (see 1); base here is
  12d4cd62, which carries 2c8dc2aa's count unchanged (T093 did not
  touch not_on_device)
5 attachments.md "A picture the account deleted is drawn nowhere":
  a paragraph "The status's count follows the same rule", and the
  attachments_not_on_device row says it
6 core gate: see Tests
```

Restate mutation (blobs fix kept, the `restate` line removed):
`a_drawing_that_learns_a_picture_deleted_restates_the_count` and
`a_drawing_that_stores_a_picture_restates_the_count` fail, 0 against 1.

## Changes

```yaml
core/crates/keepclone-sync/src/blobs.rs: not_on_device leaves out
  deleted_not_held; its doc comment says the rule
core/crates/keepclone-sync/src/engine.rs: attachments_not_on_device's
  doc comment
core/crates/keepclone-core/src/account/attachments.rs:
  attachments_not_on_device's doc comment
core/crates/keepclone-core/src/application/calls.rs: a drawing's
  download answer restates the status; doc comment
core/crates/keepclone-core/tests/application_sync.rs: five tests and
  a step-by-step transfer helper, after B171's section
core/crates/keepclone-core/tests/attachments.rs: the pin test names a
  deleted address on each path; walked_answers leaves deleted rows
  out; a helper reading addresses beside the account
core/doc/architecture/attachments.md: the count's rule, the restate,
  the row
core/doc/architecture/application-api.md: the count trap's sentence;
  AttachmentBytes restates the status
```

## Tests

Every cargo command over `CARGO_TARGET_DIR=<main checkout>/core/target`,
after touching every `.rs` under `core/crates` and `core/bindings`.
Outputs in the session scratchpad, files prefixed `B172-`.

```yaml
cargo fmt --check:                clean (B172-fmt.txt)
cargo clippy --all-targets -- -D warnings: clean (B172-clippy.txt)
cargo test --no-fail-fast:        1615 passed, 0 failed, 57 ignored
                                  (B172-test.txt); main 1610/57, +5 new
cairn arch check:                 no findings (B172-arch.txt)
cairn adr check:                  no findings (B172-adr.txt)
model gate, toolbox.md's three awk lines over keepclone-sync/src:
                                  each printed nothing (run in chat)
red on base:                      the four new claims and the pin test
                                  fail at 12d4cd62 (B172-red-on-base.txt,
                                  B172-red-on-base-2.txt)
mutations:                        B172-mutation-index.txt,
                                  -missed.txt, -open.txt, -no-restate.txt
repeat, random ids:               application_sync "count" (20 tests,
                                  the five new among them) and the pin
                                  test, 20 runs each, all green
                                  (B172-repeat20.txt)
```

No device run: the plan names none, the shell draws the number.

## Documentation

Updated: `attachments.md` (the rule, the restate, the row — and the
row's "from its row", stale since T092, now "from the note index"),
`application-api.md` (the count trap, the AttachmentBytes entry).
Left alone: ADR-0014 and ADR-0032 (Boundaries; the count's meaning is
what r2026-10-06 already says), `sync.md` (its line on the count names
when it runs, not what it counts), the shell's words (V4).

## Follow-up

None new. B212 (the copy behind the horizon) is the lead's, filed.
