# Quarantine records that cannot be applied, instead of advancing past them

# Abstract

An unreadable record is lost permanently, or wedges sync

# Context

There are two failure boundaries, not one, and this task originally covered
only the first.

**Decode.** `HttpSyncTransport._readable` skips a payload it cannot open
while the cursor advances past it. Correct for a genuinely foreign format,
wrong for a device that is only temporarily unable to read (locked keyring,
key material not yet fetched): because the cursor is forward-only, those
records are lost for good.

**Apply.** `SyncEngine._applyAll` catches only `FormatException`. A payload
that decodes but cannot be applied — a build predating the record type, a bug
in a domain's merge — behaves in one of two ways, both bad:

- a `FormatException` is skipped, and lost for the same reason as above;
- anything else propagates. The cursor is persisted *after* the page is
  applied, so the same page replays on the next tick and throws again,
  forever. Because pull runs before push, the outbox never drains either. One
  record wedges sync in both directions while the UI goes on accepting edits.

The recovery machinery for both is identical, so this is one task rather than
two quarantines.

## The decision

Settled in [ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md).
This task implements it and does not reopen it. What that decision adds
beyond holding the payload:

- **Apply is atomic per record.** Without it a throw leaves materialized
  rows holding half a version. This was the merged kinds' gap —
  `LabelRepository.applyRemote` batched and then collapsed duplicates as a
  second write, and the adoption paths wrote settings before delegating —
  and `T015` closed it: `RecordGateway.receive` now runs the whole apply in
  one transaction. What is left here is a test that pins it.
- **A held record is frozen in both directions.** Later versions of it are
  held too, which preserves per-record order; its queued outbox rows are not
  pushed. Pushing a whole-record snapshot assembled without a version this
  device could not read would overwrite content it never saw — and for kinds
  where `keepsOnlyNewestVersion` holds, the purge that follows a push makes
  that unrecoverable.
- **The domain classifies, sync holds.** A handler that cannot read what it
  was given throws a typed "unreadable" and its record is quarantined;
  anything else aborts the flush, because a full disk or a corrupt database
  is a broken device rather than a poison record. The catch must not widen to
  `catch (_)`.
- **Sanitized detail only.** `FormatException` carries its `source` and
  prints it, so the obvious implementation puts note plaintext into a field
  the user copies into a bug report.

## Dependency on the router

[ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md) puts
the ledger below the router and the meaning above it: the domain declares
whether a hold is repairable and how severe it is, because a held devices
record may block enrolling a device while a held labels record only makes
chips stale. That needs
[ADR-0023](../../../adr/0023-records-route-to-their-domain.md), which is
`T015`. `T004` is the precursor to that — it gives notes an `applyRemote`, so
all four kinds delegate to their domain — and `T015` removes the dispatch
table and the imports left behind.

**Both are done, and the seam is what the plan is written against.**
`RecordGateway` holds the registry, `receive` runs the whole apply in one
transaction — so the atomicity this task required is already met — and
`SyncEngine._released` already freezes the outbox rows of a record whose
domain is holding a version. This task adds sync's own ledger to that
union rather than building a second mechanism.

The hold that already exists is **not** this one.
[ADR-0030](../../../adr/0030-versions-arriving-under-a-live-editor.md)
holds a version arriving under a live editor: what must not be applied
*yet*, one row per record, released when the editor closes. This one holds
what **cannot** be applied, keeps the chain, and is released by a repair.
They share the outbox freeze and nothing else.

# Goal

Hold records that cannot be applied, at both the decode and the apply
boundary, and freeze the affected record in both directions until the hold
clears — so a device that is temporarily unable to read loses nothing, and a
single bad record degrades one feature instead of stopping sync.

Prerequisite for any biometric lock.

# Acceptance Criteria

- A payload that cannot be opened at the decode boundary is persisted in a
  quarantine keyed by seq and record id instead of being skipped.
- A record that decodes but cannot be applied is quarantined by the same
  mechanism, rather than skipped or thrown past the cursor.
- Applying one record is one transaction, for every kind.
- A record with anything quarantined is frozen: later versions of it are
  quarantined rather than applied, and its queued outbox rows are not pushed.
- The whole held chain is kept, not only the newest version — an intermediate
  version of a merged kind can carry entries the newest does not.
- A failure that is not a poison record — no disk space, a corrupt database —
  aborts the flush rather than quarantining anything.
- Quarantined records are retried on the next sync pass, when the keyring
  changes, and when the app version changes; the failing app version is
  recorded on the row.
- The quarantine depth is observable, so a stuck quarantine is visible rather
  than silent.
- A record is dropped only under a written rule that distinguishes a
  genuinely foreign format from a temporarily unreadable device.
- Reported detail names the record, seq, kind, app version and error type,
  and never contains the payload.
- `doc/encryption.md`'s quarantine paragraph and both architecture docs match
  the behaviour.

# Previously scoped

Until 2026-08-05 this task covered only `HttpSyncTransport._readable` — the
decode boundary — and took no position on the outbox, on atomicity, or on who
owns the quarantine. Its acceptance criteria are preserved above, widened
rather than replaced.

The apply boundary was found while reviewing `U002`: `_applyAll` catching
only `FormatException` means a non-format failure already produces the
permanent stall described above. That is the same data-integrity problem one
layer inland, and splitting it into a second task would have duplicated the
ledger, the retry triggers and the observability.

# Evidence

- `doc/adr/0024-unapplicable-records-are-quarantined.md` — the decision.
- `doc/adr/0023-records-route-to-their-domain.md` — the ownership split it
  depends on.
- `doc/encryption.md:216-224` — the quarantine paragraph, and why a biometric
  lock needs this first.
- `frontend/lib/sync/domain/http_sync_transport.dart:92-136` — `_readable`,
  the decode boundary, dropping what it cannot open.
- `frontend/lib/sync/domain/sync_engine.dart:125-138` — `_applyAll`, catching
  only `FormatException`.
- `frontend/lib/sync/domain/sync_engine.dart:88-118` — `_pullAll`, which
  persists the cursor after applying, so a throw replays the page forever.
- `frontend/lib/sync/domain/record_gateway.dart:135-173` — `receive`, the one
  crossing, and the transaction that made apply atomic.
- `frontend/lib/sync/domain/sync_engine.dart:315-327` — `_frozenRecords`, the
  outbox freeze this task joins.
- `doc/adr/0030-versions-arriving-under-a-live-editor.md` — the other inbound
  hold, and why the two must not be collapsed.
