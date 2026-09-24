# Refuse a push for a purged note, so the edit comes back as a copy

# Abstract

`B088` keeps an edit this device still owes for a note another device
purged: when the tombstone arrives, the owed edit becomes a copy and
the person is told (ADR-0013 r4). It does not reach an edit that was
**pushed after** the tombstone was written. The server stores that
push, the ack retires the outbox rows, and when the tombstone arrives
the note owes nothing, so it is forgotten whole: the edit is gone
without a word, which ADR-0013 r4 and ADR-0027 r5 forbid. The stored
row also outlives the tombstone on the account, and every other device
imports it into a note it cannot read.

Two paths reach it:

```yaml
between_pull_and_push:
  the purge lands after this pass's pull and before its push; a window
  of one pass
exit_flush:
  flush_on_exit pushes deltas without pulling first (pass.rs:164,
  EXIT_WITHOUT_PULL_MARGIN_MILLIS at :80), so an edit made on a note
  purged elsewhere since the last pull goes out on the way to the
  background - the realistic path
```

The app as built can hit it through the exit flush with ordinary use
(delete forever on one phone, finish typing on the other, leave the
app), and it loses text silently; hence v2 before `F117`.

# Context

```yaml
backend, at d04fe2b (backend/src/main/kotlin/com/keepclone/backend/sync):
  SyncService.kt:89-114   push: refusedRecords, then store per record
  SyncService.kt:173-196  refusedRecords: shape, position, room -
    nothing reads whether the record is tombstoned
  SyncService.kt:401-414  purgeRecord: deletes every version and writes
    one tombstone in one transaction (none when nothing was stored)
  SnapshotsRepository.kt:366-407  a tombstone is a row with
    deleted = true and no content; the purge keeps no live row beside it
  dto/SyncDtos.kt:119-173 the stable refusal codes
core, at d04fe2b (core/crates/keepclone-sync/src):
  push.rs:59-90   behind_checkpoint is answered by a pull in the same
    pass - the precedent for a refusal the engine answers by pulling
  push.rs:251-288 only account_full and behind_checkpoint keep rows
    queued; any other code, an unknown one included, is held for good
  pass.rs:148-165 the exit flush without a pull
  apply.rs:122-143, fork.rs:108-140  B088's copy on a tombstone; it
    counts every outbox row of the note, held or queued, as owed
docs:
  doc/architecture/wire-contract.md:87-106 the refusal codes;
  core/doc/architecture/sync.md:583-586 says the server stores the push
```

**ADR-0027's 2026-08-21 revision declined this refusal on purpose:**
"counting one would refuse an edit from a device that has not pulled
the deletion yet — which would then be dropped outright when the
tombstone arrived, the silent loss r5 forbids". With `B088` built,
that edit is no longer dropped: refused, its rows are still owed, the
pull brings the tombstone, and `B088`'s copy keeps it. The reason for
declining falls. **The maintainer approved the reversal on
2026-09-24**; this task revises ADR-0027 and says why.

A refusal by record state reads the tombstone row's `record_id` and
`deleted` and nothing else, so ADR-0001 holds; the same code applies
to every record kind, since the server cannot tell a note from a
label. A labels or devices record the settings stopped pointing at
needs nothing more: its tombstone merges the stored document, which
still holds the refused edit, into the adopted record
(`account_records.rs:203-230`).

Out of reach of any refusal: a push after the tombstone was
*collected*; the server no longer knows the record. That is ADR-0013's
resurrection case, unchanged here.

## Settled in preparation (defaults, confirmed at `ready`)

```yaml
code:        record_deleted, on every row of the record's group, no
             field; the push stays a 200 (ADR-0028 §4)
api_version: neither the version nor the floor moves (plan, Analysis)
engine:      a record refused record_deleted keeps its rows queued, not
             held; a push that may pull (Checkpoints::Allowed) pulls
             once in the same pass, so the tombstone makes the copy
             and the notice in that pass; the exit flush without a
             pull leaves it to the next pass, which pulls first
bound:       a record that pull does not end is held
             rejected-permanently under record_deleted, so nothing is
             refused on every pass for as long as a tombstone lives
message:     no change to the application API
```

Nothing has shipped, so no account holds a row stored after a
tombstone; the refusal is the whole fix, with no cleanup of the log.

# Goal

An edit pushed for a note another device purged is never stored on
the account; it comes back on this device as `B088`'s copy, and no
other device receives a row for a deleted record.

# Acceptance Criteria

- Backend, through the endpoint: a push naming a record that holds a
  tombstone is refused `record_deleted` on every row of that record,
  storing nothing and allocating no `seq` for it, while the rest of
  the batch is stored; afterwards the record holds its tombstone
  alone. A tombstoned record on a full account is refused
  `record_deleted`, not `account_full`. After the tombstone is
  collected, a push of the record is stored.
- Core, exit flush: purge on device A, then B's exit flush for an edit
  to that note: B's rows are refused and stay queued, not held; B's
  next pass leaves a copy with the edit and a `DeletedElsewhere`
  notice, no outbox row of the purged id, and A never pulls a row for
  the purged record.
- Core, between pull and push: the purge lands after B's pull and
  before its push; the same pass ends with the copy and the notice,
  and the next pass puts the copy on the account.
- A record the same-pass pull does not end is held
  `rejected-permanently` with reason `record_deleted`, and the next
  pass does not push it.
- A labels record refused `record_deleted` has the refused entry in
  the adopted labels record once its tombstone arrives.
- A `live_convergence` case drives the exit-flush path against a real
  backend.
- ADR-0027, ADR-0028 and ADR-0013 revised; `wire-contract.md`,
  `sync-loop.md`, the backend's API page and the core's sync page say
  what the code is and what the engine does with it.
- `cd backend && ./gradlew test`; `cd core && cargo fmt --check`,
  `cargo clippy --all-targets -- -D warnings`, `cargo test` clean.

# Evidence

- B088's `30-plan.md`, Boundaries ("No wire or backend change") and
  Risks ("A delta pushed after the tombstone is still lost … The
  server accepts a push for a tombstoned record"); its `50-result.md`,
  Follow-up
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
  89-196, 401-414`
- `core/crates/keepclone-sync/src/push.rs:30-90, 251-288`,
  `pass.rs:148-165`
- ADR-0027, revision 2026-08-21 ("Tombstones stay out of the
  comparison"); ADR-0013 r4, r5
