# B182 log

Lead, 2026-10-07: the preparer reported one signal: "the ADR-0013 draft says its user-owned rule against silently undoing a delete covers only deletes the server accepted. Options: keep that sentence, drop it, or have the maintainer amend the rule." Filed as RFC001; it blocks no work. The executor applies the ADR-0013 revision without the sentence on r4 until RFC001 is answered. T081: B182 does its work (V11); the lead will deprecate T081 at the accept.

## Execution, 2026-10-07

Branch `fix/B182-a-delete-never-wipes-a-restore` cut from f759ff94 (main's
tip; the plan was grounded at 37bf1931, one docs commit earlier).

Assumptions, checked against the tree before the first edit:

- No `sync_records` column holds a seq (0002-0008): held. `nextSeq`
  returns the counter incremented from 0, so 0 is never a seq: held.
- `forget_record`'s callers: held, plus a unit test in `note_index.rs`.
- `checked.rs` `tombstone` keeps the document; the account-record
  tombstone does not: held.
- `owed_deletes` is read by step 2 and by `free_unnamed`: held.
- `Exchange::Refused` carries the status only; `fetched` does not extend
  `received_records`: held.
- The fake's `purge` always writes a tombstone and counts it: held.
- The exit flush has no delete stage: held (`pass.rs` 312-317).
- `ApiTestClient.purgeRecord` is the one helper: held.

Found while reading, not in the plan: the fake server records a request's
path with its query, so `application_trash_sweep.rs` `deletes_sent`, which
compares the whole path, has to strip the query once the DELETE carries
one. `storage.rs`'s migration tests rewind a migrated file by dropping
the newest step's column, so the step-6 and step-7 tests must drop step
0009's columns too, and the step-7 test pins `LATEST_VERSION == 8`.

Where the plan changed, and why:

- **Two columns in step 0009, not one.** V3 caps the named seq below the
  lowest held or waiting row, and V4 raises it on a contiguous ack "only
  when the seq was not capped". Folding the cap into one column loses
  whether it was capped. So `sync_records` gains `applied_seq` (raised
  freely) and `unapplied_seq` (the lowest held or waiting row, taken when
  the delete forgets them), and the delete names
  `min(applied_seq, unapplied_seq - 1)` (`RecordRow::delete_names`). The
  V4 raise then needs no "not capped" condition: the cap holds whatever
  the raise does. Same behaviour as V3+V4, one more column.
- **The pictures of a taken delete go in the same pass.** With V7 as
  written, the picture deletes owed by step 3's acceptance waited for the
  next pass's step 2. Four existing tests went red on that (one in
  `application_trash_sweep.rs`, three in `keepclone-sync/tests/attachments.rs`:
  a picture deleted on the account one pass later than before). Step 3
  now runs the blob-delete stage once more after the record deletes,
  still before the pull and the push (ADR-0014 §5), so a delete nobody
  raced takes its pictures in the same pass as before. The four tests
  stay unchanged and green.
- **A note fetched back keeps `created_here`.** The fetch applies a
  refused record as one never held, which made `created_here` false; for
  a losing labels record that stopped its creator from deleting it again
  (`account_records.rs` republishes only what it created). `fetch.rs`
  keeps the flag from the tombstoned row. Caught by the V14 test.
- **A row an account record's cut let go raises `applied_seq`.** The plan's
  list of raises leaves it out. Not raising makes a delete of a losing
  labels record that holds such a row refused and fetched on every pass,
  since the fetch brings the same row back and lets it go again. The row
  was read and its writer replays what it holds after its own rebuild
  (ADR-0040), so passing it destroys nothing only that row held.
- **`config/` now imports two types from `sync/`** (the exceptions for the
  409 and the 400, and their codes), as the plan's file list asks of
  `ApiExceptionHandler`. ADR-0025 says "Nothing points back into `sync/`",
  in the paragraph under its table of slice-to-slice ports; config, the
  composition root, is not in that table, as its existing imports of
  account's and attachment's exceptions are not. Read that way, nothing is
  broken; `backend/doc/slices/sync/sync.md` and
  `backend/doc/architecture/slices.md` now say so. Named to the lead as a
  reading, in case the maintainer reads ADR-0025 otherwise.
- **ADR-0013 and ADR-0014 order their revisions oldest first**, not newest
  first as the plan says; ADR-0014 had no `## Revisions` section, so one
  was added after `## Relations`, as most records place it. The ADR-0013
  revision leaves out the r4 sentence (RFC001), as the lead asked.
- The ADR-0018 revision is the drafted text, with the bold lead moved to
  the date as that file's entries are written.

Checks, and what they ran on:

- The stack `keepclone-B182` (ports 8182/9182, the maintenance cron of
  `core/doc/architecture/sync.md`'s "The live tests") was built before
  four backend edits that only wrap lines and KDoc and name a local
  `accountId`; no behaviour differs from the commit. Taken down with
  `-v` afterwards.
- One full `cargo test` run failed `a_tick_costs_the_same_late_in_a_session`
  (the late tick 2.29 times the first, bound 2) while `./gradlew test`
  and the stack's image build ran on the same machine. It passed alone
  and in the full runs before and after, which are the counts reported.
- Can-fail checks were run as temporary mutations, each reverted before
  the commit: the fake server's purge made unconditional (what the base
  server does) turns 13 of the 17 `deletes.rs` tests, 5 of the 6
  `application_delete_race.rs` tests and the V14 test red; the cap
  removed turns the waiting-row test red; a raise on any ack turns the
  interleaved-ack test red; no ack raise turns five `deletes.rs` tests
  and `record_steps.rs`'s own-rows-in-flight test red.

Lead, review round 1: exit back, 3 findings (a fork-reset row with refetch_due can raise applied_seq over rows the reset dropped, so a Delete forever in that window is accepted; the config -> sync edge breaks ADR-0025 as written, backend/doc/slices/README.md:54 now false; a dead anchor in wire-contract.md) plus three small ones, no RFC; the reviewer ran its own mutations, the backend suite and the live checks on its own stack. The executor's ADR-0025 signal is answered by the lead without an RFC: the rule is kept as written (map the 409 and 400 inside SyncController, drop the config -> sync edge), because the smallest change keeps the rule and an ADR-0025 revision would be the maintainer's.

## Review round 1

- **Finding 1, a fork-reset note deleted before its refetch.** Fixed in
  `store::delete_here`. The fix differs from the reviewer's in one way,
  and here is why. A note deleted while it still owes a fork's refetch gets
  `unapplied_seq = 1`, so its delete names 0. That holds whatever
  `applied_seq` was or later becomes. Clearing `applied_seq` instead
  would name 0 too, but the contiguous ack raise (V4) could lift it again
  for a note deleted while its own row is out, e.g. an exit flush that
  pushes a reset note's edit before its refetch. The cap cannot be
  lifted. New test: `deletes.rs`
  `a_delete_before_a_forks_refetch_lands_is_refused_and_the_note_returns`.
  The laptop forks on the phone's checkpoint, and a tablet's row after
  the checkpoint applies in the same pull. The refetch is cut off, and
  the laptop then deletes the note. The DELETE names 0, is refused, and
  the note comes back with the tablet's text. Without the fix the same
  test sees the DELETE name the tablet's row (4), and the purge goes
  through. It ran 20 times, all green. `core/doc/architecture/sync.md`
  says so under "What the delete names".
- **Finding 2, ADR-0025.** I took the lead's decision. `SyncController` now
  maps `RecordChangedException` (409 `record_changed`) and
  `AppliedSeqInvalidException` (400 `applied_seq_invalid`) with its own
  `@ExceptionHandler`s, in the `{"error": ...}` shape. The `config ->
  sync` edge is gone from `config/meta.yml` and `ApiExceptionHandler.kt`,
  and both files are back to the base. `backend/doc/architecture/slices.md`
  is back to the base. In `backend/doc/slices/sync/sync.md`, the opening
  is back to the base, and its delete paragraph now says where the
  mapping is and why. `config.md`'s rule ("every refusal ... has a case in
  ApiExceptionHandler") now names this one exception, and `api.md` says
  the same. `cairn arch check` reports no findings.
- **Finding 3.** `wire-contract.md` now links `deletion.md#deletion`, its
  "Purging" paragraph. `deletion.md` has no heading for purging.
- **Small ones.** `RecordRow::refetch_due`'s doc now covers both states.
  The backend test is renamed `a delete naming the newest live row drops
  every row and tombstones`. `deletion.md` now says a picture whose only
  copy is on the device keeps its bytes until the server takes the
  delete, and that the others go with the next transfer's free.
- Amended into the one commit, then rebased onto `a9ad5609` with no
  conflict. Main changed no core sync code, no migration and no backend
  source. The stack was rebuilt from the rebased tree for the live
  checks.

Lead, review round 2: exit accept, 0 findings, no RFC; the reviewer re-ran the mutation for finding 1, the backend suite and the core gate (1492/0/55). Nit: deletion.md picture-bytes sentence wraps unevenly with one line over 80 columns. RFC001 (proposed) names B182 and says the work stands whichever way it is answered, so the accept is not held. Rebase onto main d33105ec ordered before the accept; the executor re-runs every suite.

Executor, rebase: tip `32f04583` on `d33105ec`, no conflicts (ADR-0018 carries D024's built_note and this revision; the deletion.md sentence rewrapped, same words). Core fmt and clippy clean, `cargo test` 1497 passed 0 failed 55 ignored; backend 211 tests 0 failures; live on my own stack (down with -v) smoke 115/115 and 37 passed; `cairn adr check` and `cairn arch check` no findings.
Lead: rebased tip 32f04583 on main d33105ec, no conflict (ADR-0018 holds D024 built_note and the B182 revision); every suite re-run by the executor: core 1497/0/55, backend 211/0, smoke 115/115, live 37/37, adr and arch checks clean. The deletion.md rewrap (same words) read by the lead.
