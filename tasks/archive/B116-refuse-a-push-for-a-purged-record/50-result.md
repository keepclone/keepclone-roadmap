# Result — B116

## Commit

```text
fix(sync): refuse a push for a deleted note, so the edit comes back

The server stored a push for a record it held a tombstone for. An edit
sent after another device deleted the note for good -- the exit flush
pushes without pulling, or the purge lands between a pass's pull and
its push -- was acked, owed by nobody when the tombstone arrived, and
lost without a word, while every other device imported the row into a
note it could not read.

The push now refuses such a record as record_deleted, on every row and
after the shape, reading the tombstone and nothing of the push. The
engine keeps the rows queued and pulls once in the same pass, shared
with a behind checkpoint, so the tombstone keeps the edit as a copy; a
record that pull does not end is held for good. ADR-0027, -0028 and
-0013 say why the 2026-08-21 decline no longer holds.

Closes B116
```

## Summary

- **Backend**: `refusedRecords` asks once per push, under the account lock,
  which of the batch's records hold a tombstone (`tombstonedRecordIds`,
  `record_id` and `deleted` only). Order is shape, tombstone, position,
  room. Every row of a tombstoned record is refused `record_deleted`, no
  `field`; the status stays 200 and the rest is stored. A collected
  tombstone refuses nothing.
- **Core**: `Refusals::of` puts `record_deleted` records beside the behind
  ones in `PullAsked`, rows queued. A push that may pull runs one
  `pull_to_drain` for both, then holds `rejected-permanently`
  (`record_deleted`) whatever the pull left in the outbox for a deleted
  record, then reseals and resends the behind ones as before. The exit
  flush without a pull does nothing more; the next pass pulls first. The
  copy is B088's, untouched.
- **Fake server**: refuses a tombstoned record the same way, in the same
  order, and can land a purge just before the next push is answered.
- No application-API change, no bindings, nothing in `mobile/`.

## Changes

```yaml
backend/…/sync/dto/SyncDtos.kt:        RECORD_DELETED and why it is not permanent for the edit
backend/…/sync/SnapshotsRepository.kt: tombstonedRecordIds
backend/…/sync/SyncService.kt:         the refusal in refusedRecords, its order, push's KDoc
backend/…/sync/SyncApiTest.kt:         refused with the rest stored; tombstone alone after; replay after purge
backend/…/account/StorageCeilingApiTest.kt: a tombstoned record on a full account hears record_deleted
backend/…/sync/TombstoneCollectionTest.kt:  after collection a push is stored
backend/tool/smoke_test.py:            one check of the refusal, in "6. deletion"
core/…/keepclone-sync/src/wire.rs:     RECORD_DELETED
core/…/keepclone-sync/src/push.rs:     PullAsked, answer_by_pulling, hold_what_the_pull_did_not_end
core/…/tests/support/fake_server.rs:   the tombstone refusal, the order split, purge_before_next_push, module doc
core/…/tests/notes.rs:                 exit flush stays queued; next pass copies; same-pass case; trash; one pull for both codes
core/…/tests/account_records.rs:       labels write reaches the adopted record; the held case
core/…/keepclone-core/tests/live_convergence.rs: the exit-flush case against a real backend
docs:  doc/architecture/wire-contract.md, sync-loop.md, deletion.md,
       backend/doc/architecture/api.md, backend/doc/slices/sync/sync.md,
       core/doc/architecture/sync.md (step 10, the tombstone trap's end,
       a new trap binding push.rs, the live tests), doc/toolbox.md
adr:   ADR-0027, ADR-0028 (entry, a §3 paragraph, depends_on ADR-0013),
       ADR-0013 (entry, binds gains push.rs); revised: 2026-09-25 on all
       three
```

Branch `fix/B116-refuse-a-push-for-a-purged-record`, one commit
`3716f4d` on base `c8c60b3`.

## Tests

```yaml
backend: ./gradlew test -> 205 tests, 0 failures (baseline 200); no
         Kotlin changed in review round 2, so not rerun there
core:    cargo fmt --check clean; clippy --all-targets -D warnings clean;
         cargo test 1172 passed, 0 failed, 43 ignored on c8c60b3
         (baseline 1151/0/42 on 6103f86; main gained tests since)
red_first: every pinning test, quoted in 40-log.md; the plan's mutation
         table was run and each mutation turned a test red
by_hand: see below
phone:   none; nothing in mobile/ changed
```

By hand, against a stack of this branch (`WEB_PORT=9116 BACKEND_PORT=8116
docker compose -p keepclone-b116 up --build -d`, taken down with `down -v`):

```yaml
smoke_test: python3 tool/smoke_test.py --base-url http://localhost:8116
            --web-url http://localhost:9116 -> 120/120 checks passed,
            the new one among them:
            "[PASS] an edit pushed for the deleted note is refused as deleted"
live_convergence: KEEPCLONE_SERVER_URL=http://localhost:8116 cargo test
            -p keepclone-core --test live_convergence -- --ignored
            -> 18 passed, 0 failed, the new
            an_edit_flushed_after_a_purge_elsewhere_comes_back_as_a_copy
            included
```

The live case was not run against a server without the refusal (that
would have meant the shared stack or a second build of `main`), so its
red is not observed; its fake-server twins are.

## Documentation

Updated as listed under Changes. The ADR entries are the drafted texts,
dated 2026-09-25, with review's wording in ADR-0013 and ADR-0027: each
states the reasoning as it stands, and ADR-0027's names the 2026-08-21
entry's reason as the one set aside. Left alone: the Dart client's docs (`frontend/` is
the read-only reference), and ADR-0027's 2026-08-21 entry, which the new
entry answers rather than rewrites.

## Deviations from the plan

- The full-account claim is tested in `StorageCeilingApiTest`, which
  already holds `limitTo`, not `SyncApiTest`.
- ADR-0028's §3 got a short paragraph beside the behind-checkpoint one,
  as veto #6 describes ("§3 gains a third neither"); the revision entry
  is the drafted text.
- The fake's single per-row fault loop was split into shape and behind
  checks so the tombstone sits between them, as on the backend. Its order
  is pinned by `a_deleted_note_on_a_full_account_is_refused_as_deleted`.

## Findings to file

- `B119`'s editor spinning on `NoSuchNote` now meets the tombstone one
  pass earlier, through the same-pass pull.
- The fake server's `purge` writes a tombstone when nothing was stored;
  the backend does not. With the refusal, the fake refuses a push the
  backend would store after such a purge.
- The settings record's derived id is reachable by `delete_record`, which
  re-creates it under a tombstoned id; the new hold bounds it but the
  record stays held until the tombstone is collected.
- `tombstonedRecordIds` binds one parameter per record id (`in
  (:recordIds)`), so a push with more than about 65k distinct records
  exceeds the JDBC bind limit. It follows the existing `records:fetch`
  pattern; `= any(:array)` would remove the limit.

## Follow-up

None beyond the findings.
