# Analysis

**Where the pass belongs.** `SyncEngine.flush` is already `pull -> push`, and
a pull that throws aborts the flush before the push. So a push can never run
on a half-read log within one flush, and the reconciliation goes between the
two. What it cannot survive is a flush that dies mid-pull and a *later* flush
finishing the drain: the cursor is persisted per page, so the second flush
would push without ever having classified anything. That is the whole reason
the rejoin needs a durable marker rather than a field on the engine.

**"Drained" is narrower than "returned".** `_pullAll` also breaks on the
cursor-did-not-advance rail (`sync_engine.dart:99`), which means the server is
misbehaving and the log was *not* read. Reconciling there would delete local
notes on the strength of a page that never arrived. `_pullAll` has to report
which of the two exits it took.

**Why head tracking is the discriminator.** A purged note leaves nothing in
the log, so "absent from the fresh pull" alone cannot distinguish a note the
account deleted from one this device created offline and never pushed.
Today `trackServerVersion` runs only for `keepsOnlyNewestVersion` kinds, so
notes have no head at all; B010 generalizes it, and this task cannot be built
before it.

**Why F043 is a dependency.** Not for the gate - nothing here needs to *hold*
a row, since a re-created row is rewritten immediately. It is the outbox
shape: F043 turns the outbox into a table with a row status, and this task
rewrites outbox rows. Building against the pre-F043 shape means writing it
twice.

# Implementation Strategy

One reconciler class with the classification in it, called by `SyncEngine`.
Keep the rule table in one place and testable without a transport: it takes
the record ids the pull delivered and the local state, and returns what to
push, what to re-create and what to drop.

The marker is a `key_value` row, set in `AuthService` at enrolment beside the
pull position it already forgets, and cleared by the reconciler once the pass
commits. Auth reaches it through `LocalAccountData`, as B006 does - no new
seam.

# Files to Modify

- `frontend/lib/auth/domain/auth_service.dart` - `_rejoinAfterSignOut` marks
  instead of skipping
- `frontend/lib/auth/domain/local_account_data.dart`,
  `frontend/lib/auth/data/database_local_account_data.dart` - the marker
- `frontend/lib/core/database/key_value_table.dart` - its key, beside
  `syncCursorKey`
- `frontend/lib/sync/domain/sync_engine.dart` - `_pullAll` reports whether it
  drained; the pass runs between pull and push
- `frontend/lib/sync/domain/` - the reconciler, new
- `frontend/lib/sync/data/sync_repository.dart` - the queries it needs, and
  applying a local payload
- B010's copy path and notice - reused, not reimplemented
- `doc/adr/0013-deletion-via-tombstone-and-purge.md`,
  `doc/adr/0003-opaque-per-device-tokens.md` - revisions
- `doc/architecture.md` (Deletion / Resurrection, and the rejoin paragraph),
  `frontend/doc/architecture.md` (the pull-position paragraph)
- `frontend/test/auth/auth_service_test.dart`,
  `frontend/test/integration/live_backend_sync_test.dart` - both assert
  B006's condition today and must be rewritten

# Task Checklist

- [x] Lift B006's condition; the pull position is forgotten either way.
- [x] Mark the rejoin durably when the device owes the account work.
- [x] `_pullAll` distinguishes a drained log from the no-advance rail, and
      starts at zero on every attempt while the mark stands — a re-read
      resumed halfway would classify against half a log.
- [x] Classify against the delivered set. Widened on 2026-08-12 from "the
      records this device owes work for" to **every record it knows the
      account had** (`record_heads` minus delivered), since an unedited note
      the account deleted lingers forever otherwise: present -> nothing;
      absent with a tracked head -> the domain is asked, and it goes; absent
      without one -> nothing, it pushes; a queued edit that is itself a trash
      -> dropped rather than restored.
- [x] Re-create through B010's copy path, drop the old queued row — through
      `RecordHandler.restoreDeleted`, so sync never names a kind and a
      non-note record is left alone rather than dropped.
- [x] ~~Apply what was pushed and re-created locally.~~ Replaced: the
      re-read no longer overwrites the local tables in the first place, so
      there is nothing to re-apply. See `40-log.md`.
- [x] Report the count through B010's notice, no modal.
- [x] ADR-0013, ADR-0003 and ADR-0027 revisions; both architecture docs.
- [x] End-to-end test in `live_backend_sync_test.dart`.
- [x] `fvm flutter analyze` and `fvm flutter test`, the latter with a
      backend up so the integration tests do not skip.

Two things the plan did not have, both found while building:

- [x] A tombstone arriving in the re-read for a record with rows in the
      outbox is left to the pass. Applying it drops the row with the record,
      so the edit would be gone before anything could keep it.
- [x] A rejoining device pushes nothing until a re-read reaches the end.

# Risks

- **B010's shapes are assumed, not seen.** The copy path, the notice and the
  head-tracking API are named here as this task expects them. Read B010's
  result first; deviations are cheap to absorb and expensive to guess.
- **The test needs a purge, and a purge needs the trash window.** `SyncEngine`
  takes `trashRetention`, so the integration harness can build a device with
  `Duration.zero` rather than waiting seven days; `_Device` currently
  constructs the engine without it.
- **Deleting local notes on the strength of a pull is the one destructive
  step here.** Every rule that decides "gone" needs a test, including the two
  that decide *not* to delete.
- **`forkedFrom` will dangle** for every note this task re-creates, since the
  original is purged. ADR-0027 accepts that; the history view has to end at
  the fork root and say so rather than fail.
