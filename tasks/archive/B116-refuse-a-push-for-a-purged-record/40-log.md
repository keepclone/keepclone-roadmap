# Log — B116

Branch `fix/B116-refuse-a-push-for-a-purged-record`, cut from `main` at
`6103f86`. The plan was read at `d04fe2b`; `git diff --stat d04fe2b
6103f86` over `backend/`, `core/crates/keepclone-sync`, `doc/adr`,
`doc/architecture` and the core's `sync.md` is empty, so no line the plan
cites moved.

## Baseline, before the first edit

```text
cd backend && ./gradlew test         BUILD SUCCESSFUL; 200 tests, 0 failures
cd core && cargo test                1151 passed, 0 failed, 42 ignored
grep '"record_deleted"' SyncDtos.kt  nothing
grep RECORD_DELETED wire.rs push.rs  nothing
grep record_deleted fake_server.rs   nothing
grep "stores it under the purged id" core/doc/architecture/sync.md
                                     586:is not caught here: the server stores it under the purged id.
grep -c record_deleted (3 docs)      0, 0, 0
grep -c B116 (3 ADRs)                0, 0, 0
cairn adr check                      no findings
cairn arch check                     10 findings (unused)
```

## Fake server before the engine

With the fake's tombstone refusal in and no engine change, the whole core
suite stayed green (1151 passed, 0 failed) — the existing tests do not
depend on a push after a purge being stored. That includes
`a_record_deleted_on_one_device_is_gone_on_the_other`, the settings case
the Risks name.

The fake's `refusal` was split to follow the backend's order: the shape
faults (`shape_fault`, `cut_fault`) across the group, then the tombstone,
then `behind_fault`, then the room. The old single loop mixed the shape
and the behind check row by row; the order within a group now matches
`SyncService.refusedRecords`.

## Seen red

Backend, through the endpoint, before the service change (`./gradlew
test`, 205 tests, 4 failed):

```text
StorageCeilingApiTest > a record the account deleted is refused as deleted however full the account is() FAILED
  Expecting actual: [(8d01cb7c-…, account_full)]
  to contain exactly (and in same order): [(8d01cb7c-…, record_deleted)]
SyncApiTest > a change stored before the purge and replayed after it is refused() FAILED
  Expected size: 1 but was: 0 in: []
SyncApiTest > a record the account deleted holds its tombstone alone after a refused push() FAILED
  Expected size: 1 but was: 2 in:
  [{"seq":2,…,"deleted":true,…},
   {"seq":3,…,"content_json":"{\"document\":\"v1\"}","deleted":false,…,"kind":"delta"}]
SyncApiTest > a push for a record the account deleted is refused and the rest is stored() FAILED
  Expecting actual: [] to contain exactly in any order:
  [(ff201024-…, record_deleted), (fc69b3a4-…, record_deleted)]
```

The backend's "drop the tombstone check" is that run; "room before the
tombstone" answers the full-account case exactly as it did there,
`account_full` instead of `record_deleted`.

Core, with the fake's refusal and no engine change (this is also the
mutation "map `record_deleted` to `for_good`": any code the engine did
not know was held for good):

```text
an_edit_flushed_on_exit_for_a_note_purged_elsewhere_stays_queued  FAILED
  [HoldDetail { …, kind: Delta, reason: RejectedPermanently, error_type: Some("record_deleted") }]
```

The between-pull-and-push and both-codes tests failed in that run too,
but for a test defect (below), so their red is taken from the runs after
the fix.

Core, with the fake's tombstone refusal switched off (`if false &&`), the
mutation "remove the fake's tombstone refusal":

```text
notes.rs: 5 failed
  a_note_in_this_devices_trash_refused_as_deleted_leaves_no_copy
    assertion failed: account.server.refusals().contains(&RECORD_DELETED.to_owned())
  a_purge_landing_between_pull_and_push_is_answered_in_the_same_pass
    left: 1
  an_edit_flushed_on_exit_for_a_note_purged_elsewhere_stays_queued   notes.rs:697 []
  the_pass_after_an_exit_flush_refused_so_keeps_the_edit_as_a_copy  notes.rs:697 []
  a_record_behind_and_one_deleted_in_one_answer_share_one_pull
    ["pulled_through_seq_behind_checkpoint"]
account_records.rs: 2 failed
  a_record_refused_as_deleted_that_the_pull_does_not_end_is_held
    assertion `left == right` failed: []  left: 0
  a_labels_write_refused_as_deleted_reaches_the_adopted_record   []
```

Engine mutations, after the change:

```text
drop hold_what_the_pull_did_not_end
  a_record_refused_as_deleted_that_the_pull_does_not_end_is_held  FAILED
    assertion `left == right` failed: []  left: 0
a second pull_to_drain when a behind record comes back beside a deleted one
  a_record_behind_and_one_deleted_in_one_answer_share_one_pull  FAILED
    left: 5  right: 4
drop the same-pass pull for a deleted record (asks_nothing reads behind only)
  a_purge_landing_between_pull_and_push_is_answered_in_the_same_pass  FAILED
    left: 1  right: 3
  a_record_refused_as_deleted_that_the_pull_does_not_end_is_held  FAILED
    left: 0  right: 1
```

Each mutation was reverted, and the full `cargo test` rerun after the
last one: 1158 passed, 0 failed, 43 ignored.

## Corrections during the work

- The first core run of the between-pull-and-push and the both-codes
  tests used `pass()` right after typing, so the edit was not due and
  was never pushed; the fake's purge never fired in the second one.
  Both now `settle()`, and the pull count in the first is 3 (the pass's
  own pull is one empty page), not 4 as first written.
- `JdbcClient`'s `query(String::class.java).set()` is a platform
  `Set<String?>`; the repository maps the column by name instead.

## What stays green by design

- `a push for a record whose tombstone was collected is stored`
  (TombstoneCollectionTest) is green before and after: it pins that the
  refusal ends with the tombstone, which no mutation of the table breaks
  short of refusing records the log no longer knows.
- `a_note_in_this_devices_trash_refused_as_deleted_leaves_no_copy` pins
  r5 through the refusal; it goes red only with the fake's refusal off
  (above), since with or without the engine change the tombstone's rule
  1 drops the rows.
- "A replayed push of a live record is answered as before" is the
  existing `a replayed push stores nothing new and consumes no sequence`
  and `replaying a partly refused push stores and allocates nothing new`,
  both green after the change.
- The mutation "skip the check for a replayed change id" is inert: the
  purge deletes the row, so a replay of a row stored before it finds no
  `seq` and is no replay to the server. The replay-after-purge test pins
  the outcome whichever way the check is written; "read where `deleted =
  false`" turns every backend refusal test red.

## ADR-0028's body

The plan's veto #6 says §3 "gains a third neither". Besides the drafted
revision entry, §3 got a four-line paragraph after the behind-checkpoint
one, in the drafted entry's words, as the 2026-09-17 revision did for
`pulled_through_seq_behind_checkpoint`. ADR-0027 and ADR-0013 got the
drafted entries alone.

## By hand

Stack `keepclone-b116` on 8116/9116, built from this branch, taken down
with `-v` afterwards. `smoke_test.py`: 120/120 checks passed, including
`[PASS] an edit pushed for the deleted note is refused as deleted --
{"seq_by_client_change_id": {}, "rejected": [{…, "reason":
"record_deleted"}]}`. `live_convergence -- --ignored`: 18 passed, 0
failed, `an_edit_flushed_after_a_purge_elsewhere_comes_back_as_a_copy`
among them. Not run against a server without the refusal.

## Done gate

```text
cd backend && ./gradlew test                        BUILD SUCCESSFUL; 205 tests, 0 failures, 0 errors
  (the last invocation was up to date — no backend source changed after
  the executed green run of the same 205)
cd core && cargo fmt --check                        clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings  clean (exit 0)
cd core && cargo test                               1158 passed, 0 failed, 43 ignored
grep -n '"record_deleted"' …/SyncDtos.kt            177:const val RECORD_DELETED = "record_deleted"
grep -n -A15 "fun tombstonedRecordIds" … | grep -c content_json   0
grep -n RECORD_DELETED …/wire.rs                    77:pub const RECORD_DELETED: &str = "record_deleted";
grep -n RECORD_DELETED …/push.rs                    17, 99, 324
grep -n record_deleted …/fake_server.rs             16, 51
grep -n "stores it under the purged id" …/sync.md   nothing
grep -c record_deleted wire-contract / api / core sync.md   1, 2, 6
grep -c B116 ADR-0027 / ADR-0028 / ADR-0013         1, 1, 1
git diff --stat -- core/…/application core/bindings mobile   empty
cairn adr check                                     no findings
cairn arch check                                    10 findings (unused), the baseline's count
```

## Round 2 (review)

Rebased onto `0cddf6b` (F149, mobile only), no conflict. The review asked
for four things, all done and amended into the one commit.

1. **The fake's refusal order was pinned by no core test.** Added
   `a_deleted_note_on_a_full_account_is_refused_as_deleted` (notes.rs):
   both notes typed, `purge_before_next_push(&id)`, `set_limit_bytes(Some(0))`,
   `settle()`. It asserts one `account_full` and one `record_deleted`, 3
   pulls, one `DeletedElsewhere` notice, nothing held, only `other`
   queued. Red with the fake's room check moved before the tombstone
   check:

   ```text
   thread 'a_deleted_note_on_a_full_account_is_refused_as_deleted' panicked at crates/keepclone-sync/tests/notes.rs:825:5:
   assertion `left == right` failed
     left: ["account_full", "account_full"]
    right: ["account_full", "record_deleted"]
   ```

   The first version compared the refusals in order and failed once in
   the full suite, with `left: ["record_deleted", "account_full"]`: the
   fake records refusals in outbox order, and that follows the two
   random note ids. The test sorts them now; 8 repeated runs green, and
   the mutation above still turns it red. The mutation was reverted
   (`git status` shows the fake unchanged).
2. ADR-0028 gains `depends_on: [ADR-0013]`; no reverse edge. `cairn adr
   graph ADR-0028` lists it under `depends_on`.
3. ADR-0028 §3: "is neither, either", rewrapped. `doc/toolbox.md`: the
   `live_convergence` paragraph rewrapped; no added line in `doc/` is
   over 80 characters.
4. The two entries state the reasoning as it stands. ADR-0013: "The
   server refuses a push…". ADR-0027: the entry's title line reads
   "refused, against the 2026-08-21 entry's reason for leaving tombstones
   out", and the body says that reason "rested on no copy being made
   there"; with ADR-0013's copy "refusing is what brings the edit back".
   No "now" is left in either entry.

```text
cd core && cargo fmt --check                          clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings  clean (exit 0)
cd core && cargo test                                 1159 passed, 0 failed, 43 ignored
cairn adr check                                       no findings
git diff --stat -- backend                            empty (backend gate not rerun, as asked)
git diff --stat 0cddf6b -- core/…/application core/bindings mobile   empty
```

Rebased again onto `c8c60b3` (B107), no conflict, tip `3716f4d`:

```text
cd core && cargo fmt --check                          clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings  clean (exit 0)
cd core && cargo test                                 1172 passed, 0 failed, 43 ignored
cairn adr check                                       no findings
git diff --stat c8c60b3 -- core/…/application core/bindings mobile frontend   empty
```

