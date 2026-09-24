# Refuse a push for a purged note, so the edit comes back as a copy

# Abstract

`B088` keeps an edit this device still owes for a note another device
purged: when the tombstone arrives, the owed edit becomes a copy and
the person is told (ADR-0013 r4). It does not reach an edit that was
**pushed after** the tombstone was written. The server stores that
push, the ack retires the outbox rows, and when the tombstone arrives
the note owes nothing, so it is forgotten whole: the edit is gone
without a word, which ADR-0013 r5 forbids. The stored row also
outlives the tombstone on the account, and every other device imports
it into a note it cannot read.

Two paths reach it:

```yaml
between_pull_and_push:
  the purge lands after this pass's pull and before its push; a window
  of one pass
exit_flush:
  flush_on_exit pushes deltas without pulling first (pass.rs:78-80,
  EXIT_WITHOUT_PULL_MARGIN_MILLIS, 30 days inside the horizon), so an
  edit made on a note purged elsewhere since the last pull goes out
  on the way to the background - the realistic path
```

The app as built can hit it through the exit flush with ordinary use
(delete forever on one phone, finish typing on the other, leave the
app), and it loses text silently; hence v2 before `F117`.

# Context

```yaml
backend, at f14ed83 (backend/src/main/kotlin/com/keepclone/backend/sync):
  SyncService.kt:90-135  push: refusedRecords, then store per record
  SyncService.kt:173-196 refusedRecords: shapeRefusal, positionRefusal,
    chargeFor - nothing reads whether the record is tombstoned
  SyncService.kt:402-418 purgeRecord: deletes every version and writes
    one tombstone (replaceTombstone) in one transaction
  dto/SyncDtos.kt:127-173 the stable refusal codes
core, at f14ed83 (core/crates/keepclone-sync/src):
  push.rs:54-89   a checkpoint refused behind_checkpoint is answered by
    pulling, sealing again and pushing once more in the same pass -
    the precedent for a refusal the engine answers by pulling
  push.rs:120-125 a refused record keeps its rows queued only for
    ACCOUNT_FULL and behind_checkpoint; every other refusal is held
  pass.rs:78-80, 142-200 the exit flush without a pull
docs:
  doc/architecture/wire-contract.md:88-106 the refusal codes, and
    "There is no claim about the version a push supersedes and no
    refusal for racing another writer"
```

**ADR-0027's 2026-08-21 revision declined this refusal on purpose:**
"counting one would refuse an edit from a device that has not pulled
the deletion yet — which would then be dropped outright when the
tombstone arrived, the silent loss r5 forbids". With `B088` built,
that edit is no longer dropped: refused, its rows stay queued, the
pull brings the tombstone, and `B088`'s copy keeps it. The reason for
declining falls, so this task revises ADR-0027 and names it.

A refusal by record state reads metadata only (the tombstone row has
no content), so ADR-0001 holds; the new code is a wire change under
ADR-0040 and `wire-contract.md`, and the same code applies to every
record kind, since the server cannot tell a note from a label.

Out of reach of any refusal: a push after the tombstone was
*collected* (ADR-0013's collection); the server no longer knows the
record. That is ADR-0013's resurrection case, unchanged here.

## Open question: the engine's answer

A new code (for example `record_deleted`) that keeps the rows queued
and pulls in the same pass, as `behind_checkpoint` does, so the
tombstone reaches `B088`'s copy at once — or keeps them queued and
leaves the pull to the next pass. For account records (labels,
devices, settings) the tombstone takes the ordinary
`merge_deleted_into_adopted` route; whether a refused label edit needs
anything more is to be read.

Nothing has shipped, so no account holds a row stored after a
tombstone; the refusal is the whole fix, with no cleanup of the log.

# Goal

An edit pushed for a note another device purged is never stored on
the account; it comes back on this device as `B088`'s copy, and no
other device receives a row for a deleted record.

# Acceptance Criteria

- Backend: a push naming a record that has a tombstone is refused per
  record under a stable code, storing nothing for it, while the rest
  of the batch is stored (integration test through the endpoint).
- Core: purge on device A, then device B's exit flush for an edit to
  that note: B's edit is refused, and B's next pass leaves a copy with
  the edit and `B088`'s notice; A never sees a row for the purged
  record (core test against the fake server, and a `live_sync` case).
- The between-pull-and-push path ends the same way.
- ADR-0027 revised (the declined refusal, and why it is taken now);
  `wire-contract.md` lists the code; ADR-0013's page states what an
  edit pushed after a purge becomes.
- `cd backend && ./gradlew test`; `cd core && cargo fmt --check`,
  `cargo clippy --all-targets -- -D warnings`, `cargo test` clean.

# Evidence

- B088's `30-plan.md`, Boundaries ("No wire or backend change") and
  Risks ("A delta pushed after the tombstone is still lost … The
  server accepts a push for a tombstoned record")
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
  90-196, 402-418`
- `core/crates/keepclone-sync/src/push.rs:54-125`, `pass.rs:78-80`
- ADR-0027, revision 2026-08-21 ("Tombstones stay out of the
  comparison"); ADR-0013 r4, r5
