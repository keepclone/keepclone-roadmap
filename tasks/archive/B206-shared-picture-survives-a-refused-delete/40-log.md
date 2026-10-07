# B206 — log

Executed under the v2.1 lead, on
`fix/B206-shared-picture-survives-a-refused-delete` cut from main
`80e25787`. V1-V7 were read by the lead on 2026-10-07 and taken as its
decision.

## Assumptions, checked before the first edit

- **`blob_deletes.waits_on` is touched only in `blobs.rs`,
  `migrations.rs` and `storage.rs`** — held. A grep for `waits_on` and
  `blob_deletes` over `core/` finds only those three in code, plus
  `sync.md` and `attachments.md` in docs.
- **A deleted-here note ends only through `record_delete_answered`,
  `fetched`, `apply_tombstone` and `row_applied`** — held. Every
  `store::forget_record` caller was read: `delete_here` (the delete
  itself), `pass.rs` (taken), `fetch.rs` `forget_refused_deletes`
  (followed by `row_applied` or `owe_deletes_waiting_on` in the same
  transaction), `apply_tombstone`, and `account_records.rs:202`, which
  forgets an account record, never a note. A sign-out rebuilds the
  schema, waits included.
- **`attachments.rs`'s `also_name` and the fake server's
  `refuse_record`** — held. `refuse_record` refuses one record's push and
  stores the rest. The keep-window test refuses the copy with
  `content_too_large` (the row is held on the keeping device), not
  `account_full`, so the keeping device is not left in the full state
  for its later push.
- **SQLite's `DROP COLUMN` runs on both targets** — held: step 0006
  uses it.

## Red on the base

Both reproductions were written first and run on the base code (the
tests only, nothing else changed):

- `application_copies.rs`
  `a_note_kept_from_its_copy_returns_with_its_pictures_after_both_go`:
  FAILED at the assertion that no DELETE of a copy picture was sent
  (`left: 1, right: 0`). The asserts before it passed: the note's rows
  are all live and the copy's account history is one tombstone, so the
  window was reached as the description draws it.
- `deletes.rs`
  `a_shared_picture_stays_when_the_first_note_deleted_comes_back`:
  FAILED, "the delete went", `left: 1, right: 0`.
- Also red on the base, as the plan expects: the one-write case with the
  first refused, the other note deleted elsewhere meanwhile, the other
  note dropping the picture meanwhile, the stop before the fetch (each
  "the delete went"), and the only-copy test ("freed while one waits":
  the base sent the delete, the debt settled, and the free took the only
  copy). Green on the base, as guards: the refused note deleted second,
  the one-write case with the second refused, both taken, and the note
  taken while the other still names the picture.

## Choices inside the plan

- **Names**: the private write is `wait_on_note` (the table's row is "a
  wait"). `owe_deletes_waiting_on` and `drop_deletes_waiting_on` keep
  their names: their callers' sentences still read true — the first
  ends the note's waits, so what they held back is owed; the second
  drops the deletes of the addresses it waited on.
- **`queue_deletes_of_note`** writes the wait before the debt, and the
  debt only when no other note names the address, as V2 says.
- **The sync-level claims live in `deletes.rs`**, beside `until` and
  `and_on`, which the tombstone, stop and only-copy cases need; the
  three attach helpers are small copies of `attachments.rs`'s.
- **`back_with_its_picture` runs one more pass** before asserting: a
  debt left behind after the note came back would otherwise go only in
  a pass the test never ran.
- **ADR-0014's front matter** keeps `revised: [..., 2026-10-07]` as it
  is: the new entry has the same date as B182's.

## Not run

The plan's wasm build and browser check: the lead's brief names the
three core lines and the two cairn checks only. Step 0010 is
`CREATE TABLE`, `CREATE INDEX`, `INSERT ... SELECT` and a `DROP COLUMN`
of a column in no index, which step 0006 already runs on both targets.

Lead, review round 1: exit back, 1 finding (no test guards the free keeping the only copy of a picture while a wait names it, V5; the reviewer left a probe test in the scratchpad), no RFC; the reviewer ran four mutations, the wasm build and the browser check. Nits: the storage test copies the owed_deletes query instead of running it; attachments.md keeps "as before"; the B182 tests stay green under the first mutation.

## Review round 1

- **Finding 1 (V5 unguarded)** — fixed. The reviewer's probe is in
  `deletes.rs` as
  `a_wait_alone_keeps_the_only_copy_of_a_picture_no_note_names`,
  unchanged but for its name and a doc comment. With `kept_deletes`
  reading `blob_deletes` alone it fails, "freed while it waits"; the
  other 28 tests in `deletes.rs` and all of `attachments.rs` stay green,
  as the reviewer found. Reverted. 20 runs of `deletes.rs`, all green.
- **The storage test copied the query** — fixed. The query now runs
  where it lives: a unit test in `blobs.rs`
  (`a_file_at_step_nine_sends_its_owed_delete_and_holds_its_waiting_one`)
  rewinds a database to step 9, migrates it, and asks `owed_deletes`,
  `kept_deletes` and `owe_deletes_waiting_on`. The storage test keeps
  the schema claims only (renamed
  `a_file_at_step_nine_moves_each_wait_to_a_row_of_its_own`).
- **"as before" in attachments.md** — removed.
- **The first mutation's count** — the result now says 9 (8 in
  `deletes.rs` and the keep-window test).
- **Rebase onto 6efa77af** — no textual conflict (`checked.rs` is not in
  this change). One semantic one: B124 added a `delete_forever` helper
  to `application_copies.rs` with the same body as the keep-window
  test's; mine was removed and the test uses B124's. Afterwards
  `cargo test` 1539 passed, 0 failed, 55 ignored; fmt, clippy,
  `cairn adr check` and `cairn arch check` clean.
Lead, review round 2: exit accept, 0 findings, no RFC; the reviewer re-ran the mutation and the core gate (1539/0/55). The ADR-0014 revision entry this task adds is for the maintainer to read at their leisure; nothing waits on it.
Lead: rebased onto main 10a5fd34 (clean, mobile only since 6efa77af): tip d44b4da1; cargo fmt --check and cargo test --no-fail-fast re-run by the lead on the agent2 target, every suite ok; adr and arch checks clean.
