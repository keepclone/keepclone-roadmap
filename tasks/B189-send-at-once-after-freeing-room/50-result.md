# Result — B189

## Commit

Tip `ac6587fd` on `fix/B189-send-at-once-after-freeing-room`, on
`2c0296f1` (cut from `8e50fdce`, rebased by the lead; review round 1
folded in with `--amend`), committed under the lead's permission:

```
fix(sync): send what waits as soon as this device frees room on a full account

A full account's storage was read at most once a minute, so after the
person emptied the trash or removed a picture the waiting edits stayed
queued, and "out of storage" stood, until the minute had passed. A
delete the server took (a record's 200, a blob's 204) now makes the
read due, and the push of the same pass uses the room. A refused delete
and the fold's checkpoints bring nothing forward.

Closes B189
```

Steps the lead took over (brief): the status changes (`in-progress`, and
`roady task review`), the commit, and the slot (agent3, `core/target`
cleaned first).

## Summary

Two calls of the existing `read_storage_on_next_push()` (F144's forget),
each on a delete answer's 2xx arm:

- `transfer.rs` `blob_delete_answered`: on `BlobExchange::Answered` (204).
- `pass.rs` `record_delete_answered`: on `Exchange::Answered` (200,
  `purged_count` 0 included).

Nothing else moves: the floor, `push()`, `storage_answered`, the
baseline, the fold, the `Out` variants and what an answer does to the
rows are as they were. Where to look: the two arms, then
`tests/freeing_room.rs`.

## Acceptance Criteria

Red = run on the engine before the edit (base code, new tests), output in
the scratchpad as `B189-red-*.txt`.

| # | criterion | evidence | red |
| - | --- | --- | --- |
| 1 | full, read 10 s ago, record delete owed: one pass deletes, reads once, leaves full, stores what waited | `freeing_room.rs` `a_note_deleted_on_a_full_account_lets_what_waited_go_on_the_same_pass` | fails, reads 0 ≠ 1; and under M1 |
| 2 | the same with a picture's delete | `a_picture_removed_on_a_full_account_lets_what_waited_go_on_the_same_pass` | fails, reads 0 ≠ 1; and under M2 |
| 3 | several deletes, one read | `a_pass_sending_several_deletes_reads_the_storage_once` (2 record deletes + 1 blob delete, 1 read) | fails, reads 0 ≠ 1; no mutation reads twice (see Tests) |
| 4 | a refused delete (`record_changed`) does not bring the read forward | `a_delete_refused_as_changed_reads_no_storage_inside_the_minute` | green on base, as it must be; fails under M3 |
| 4b | a picture delete answered other than 204 (here 410) does not bring the read forward (review round 1) | `a_picture_delete_answered_gone_reads_no_storage_inside_the_minute`, over the fake server's `answer_blob_deletes_with` | green on base, as it must be; fails under M6, reads 2 ≠ 0 |
| 5 | delete taken, pass ended before its push: the next pass reads inside the minute | `a_delete_taken_by_a_pass_that_ends_before_its_push_makes_the_next_read` (pull unreachable) | fails, reads 0 ≠ 1; and under M1 |
| — | a retry answered "nothing left" still counts (plan, V1) | `a_retried_delete_answered_with_nothing_left_still_makes_the_read` | fails, reads 0 ≠ 1; and under M5 |
| 6 | full, nothing owed, read 10 s ago: no read; `server_states.rs` unchanged | `server_states.rs` not in the diff (`git diff 8e50fdce --stat`); its 15 tests green; `application_full.rs` `a_due_pass_inside_the_minute_reads_nothing_and_stays_full` green | — |
| 7 | not full: no storage read for a delete | `a_delete_on_an_account_that_is_not_full_reads_no_storage` | green on base; fails under M4 |
| 8 | through the API: full, `EmptyTrash`, a due `SyncPass` inside the minute leaves full and stores what waited | `application_full.rs` `emptying_the_trash_on_a_full_account_sends_what_waited_on_the_next_pass`; also checks the `EmptyTrash` reply and the pass's `Completed` | fails, reads 1 ≠ 2; and under M1 |
| 9 | the four docs say what brings the read forward | `push.rs` (`READ_WHILE_FULL_EVERY_MILLIS`, `read_storage_on_next_push`), `core/doc/architecture/sync.md` (SD steps 2–3, "When a full account's storage is read"), `doc/architecture/sync-loop.md` ("A full account") | — |
| 10 | the core gate is clean | fmt, clippy, test below | — |

Mutations, each run against `freeing_room.rs` (M1 also `application_full.rs`)
and reverted:

| id | mutation | failed |
| - | --- | --- |
| M1 | record delete's forget removed | note deleted, ended before push, retry, the API's empty-trash test |
| M2 | blob delete's forget removed | picture removed |
| M3 | a refused record delete forgets too | refused as changed |
| M4 | `push()` reads on a forgotten stamp whatever the state | not full |
| M5 | forget only when `purged_count > 0` | retry answered "nothing left" |
| M6 | every blob answer that settles the debt forgets (`_ => true`) | picture delete answered gone (`B189-r2-m6.txt`) |

## Changes

- `core/crates/keepclone-sync/src/transfer.rs`: `blob_delete_answered`
  forgets the stamp on a 204; its doc says why.
- `core/crates/keepclone-sync/src/pass.rs`: `record_delete_answered`
  forgets the stamp on a 200; its doc and the module doc's "blob deletes
  go first" paragraph say why.
- `core/crates/keepclone-sync/src/push.rs`: docs only — the floor's and
  the forget's doc name both callers, once per pass, both ways into full.
- `core/crates/keepclone-sync/tests/freeing_room.rs` (new): the eight
  engine claims.
- `core/crates/keepclone-sync/tests/support/fake_server.rs`:
  `answer_blob_deletes_with(status)`, every blob `DELETE` answered with
  that status and nothing deleted; doc comment on `total_bytes` (it
  counts the rows alone).
- `core/crates/keepclone-core/tests/application_full.rs`: the person's
  story through the command boundary; module doc names the free.
- `core/doc/architecture/sync.md`, `doc/architecture/sync-loop.md`: as
  in criterion 9; also the fold's "at most once a minute" sentence.
- `mobile/doc/architecture/sync.md`: coming back to the front reads on
  the floor, unless the pass sends a delete the server takes (doc only,
  at the lead's instruction; `mobile/` code untouched).

## Tests

```yaml
cargo fmt --check:                   clean
cargo clippy --all-targets -D warnings: clean
cargo test --no-fail-fast:
  base 8e50fdce: 110 binaries, 1974 passed, 0 failed, 63 ignored
  tip  eec321a7: 111 binaries, 1982 passed, 0 failed, 63 ignored  # +7 +1
review round 1, tip ac6587fd (B189-r2-*):
  cargo fmt --check, clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast -p keepclone-sync: 411 passed, 0 failed, 6 ignored
    (freeing_room 8)
  cargo test -p keepclone-core --test application_full: 6 passed, 0 failed
cairn arch check:                    no findings (pre-commit hook, both commits)
live suite, at b189c89b, not rerun after round 1 (lead) (own stack keepclone-b189, :8189/:9189,
  KEEPCLONE_SYNC_MAINTENANCECRON="*/2 * * * * *", taken down with -v):
  live_account 6, live_attachments 4, live_convergence 20,
  live_session 2, live_sync 5: 37 passed, 0 failed
not run (plan): binding build, Flutter checks, backend suite, emulator walk (V7)
```

## Documentation

Updated as in Changes. Left alone: `core/doc/architecture/application-api.md`'s
`SyncNow` paragraph, which stays true; the facade's
`read_storage_on_next_push` doc (Boundaries); no ADR.

## Follow-up

None filed.
