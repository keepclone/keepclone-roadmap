# Analysis

The seam this task waited for exists. `T015` landed `RecordGateway`, so a
record crosses in one place, `receive` runs the whole apply in one
transaction, and every kind has a `RecordHandler`. That closes two of the
four questions the previous plan left open.

## What is already true, and must only be tested

- **Apply is atomic per record, for every kind.** `RecordGateway.receive`
  wraps the adoption, the payload and any republish in one
  `Transactor.run`. `ADR-0024`'s 2026-08-11 revision records this. No work
  beyond a test that a half-failing apply leaves no rows.
- **The outbox already has a freeze point.** `SyncEngine._released` calls
  `_frozenRecords`, which asks the gateway whether the owning domain is
  holding a version. This task adds sync's own ledger to that same union;
  it does not build a second mechanism.

## The hold that already exists is not this one

`ADR-0030` holds a version arriving under a live editor
(`held_note_versions`, `NoteService.isHolding`). It looks like a quarantine
and obeys opposite rules: it holds what must not be applied *yet*, keeps one
row per record, and is released by an editor closing. This one holds what
**cannot** be applied, keeps the chain, and is released by a repair. Two
tables, two reason meanings, one shared consequence — the outbox freeze.
Collapsing them is a bug (`ADR-0024`, 2026-08-12 revision).

## Decisions taken in preparation (2026-08-12, with the user)

1. **Readable state and logs only.** Depth and a sanitized detail list are
   exposed as readable state on `SyncModule`, the way `pendingChangeCount`
   is. No screen, no retry button, no "your edit is waiting" banner: `F001`
   owns the indicator and `F043` owns the typed hold-reason vocabulary, and
   building either here would be reworked by them.
2. **A held row stores the wire envelope**, exactly as it came off the
   wire, for both boundaries. One row shape, one replay path — decode →
   route → apply — and nothing new lands plaintext at rest. A field this
   build does not understand survives the wait, which is what `F042` needs.
3. **Read fails is unreadable; write fails aborts the flush.** A
   `FormatException` — or an explicit `UnreadableRecord` — raised while
   *reading* the payload (`RecordPayload.decode`, `RecordKind.fromWire`,
   `RecordHandler.jsonToPayload`) is a poison record and is held. Anything
   out of the *write* propagates and aborts the flush, because a full disk
   or a corrupt database is a broken device (`ADR-0024` §5). The catch never
   widens to `catch (_)`.

## Two rules to write down

- **Nothing is dropped in v1.** The acceptance criterion asking for a
  written drop rule is met by deciding there is no automatic drop: a
  genuinely foreign format is indistinguishable from a build that has not
  shipped yet, and the ledger's growth is the accepted cost (`ADR-0024`,
  "Cost accepted"). Observable depth is the mitigation. Say so in
  `frontend/doc/architecture.md`.
- **Only a constant naming the failure is kept, never a message.**
  `FormatException` carries its `source`, and worse, `parseRecordTime` puts
  the offending payload field into its `message`. So the ledger and the log
  record one of a handful of constants and nothing else. This is the trap
  `ADR-0024` §9 names, one layer deeper than it names it.

## Ordering

Unchanged. B003 sits after `T001` and before `F042` and `F043`, both of
which declare it as a dependency: `F042`'s bottom rung lands in this
ledger, `F043` generalises this freeze into the gate. Its milestone
position needs no revisiting.

---

# Implementation Strategy

## 1. The ledger

`sync/data/quarantined_records_table.dart` — one row per held *version*,
keyed by `seq`, which is unique on the wire and is also the replay order:

- `seq` (primary key) — the version; the replay order; part of the report.
- `recordId` — what is frozen, in both directions.
- `kind`, nullable — unknown at the decode boundary, because the kind is
  inside the payload that would not open.
- `clientChangeId` — what `trackHead` needs when the hold finally clears.
- `envelope` — the wire envelope, verbatim, replayed as it stands.
- `failedInAppVersion` — `ADR-0024` §7: diagnostic, and the upgrade story.
- `errorType` — a constant naming the failure, alone. Built as a short
  reason code rather than the exception's type name: `FormatException` says
  nothing a user could act on, and the alternative — its message — is the
  leak below.

Register it in `AppDatabase`. `schemaVersion` stays 1, per the standing
note there: there is no installation worth migrating.

`sync/data/quarantine_repository.dart` — rows and queries only:
`hold`, `heldRecordIds`, `heldInSeqOrder`, `release(seq)`, `depth`,
`details`, `forgetRecord`. No `restamp`: a retry that fails holds the same
`seq` again, and the upsert is the restamp.

Two domain types, and the split is deliberate:
`QuarantinedRecord` (carries the envelope, for replay) and
`QuarantineDetail` (record id, seq, kind, app version, error type — **no
envelope**), so the readable state cannot leak a payload by construction
rather than by care.

## 2. The decode boundary stops classifying

`HttpSyncTransport._readable` currently decides that an unopenable payload
is not worth returning. Make the failure a value instead:

```dart
sealed class RemoteContent { final String envelope; }
final class ReadableContent extends RemoteContent { final String payloadJson; }
final class UnreadableContent extends RemoteContent { final String errorType; }
```

`RemoteSnapshot.content` is null exactly when `deleted`. A sealed type
rather than a third nullable field: the file already documents one
invariant in prose, and the compiler should carry the second.

Add `SyncTransport.reopen(String envelope, {required String recordId})`,
which opens an envelope this device already holds without going to the
server. The codec belongs to the transport
(`frontend/doc/architecture.md`), and this is what keeps the replay path
identical to the arrival path rather than giving `SyncEngine` a codec.

## 3. The apply boundary declares unreadable

`sync/domain/unreadable_record.dart`:

```dart
class UnreadableRecord implements Exception {
  const UnreadableRecord(this.errorType);
  final String errorType;
}
```

- `RecordPayload.decode` and `RecordKind.fromWire` throw it instead of
  `FormatException` — "not an object" and "unknown kind" are exactly the
  records `ADR-0018`'s inert-skip lost.
- `RecordHandler.applyRecord` runs `jsonToPayload` inside `readPayload`,
  which turns a read failure into `UnreadableRecord`; the bound apply that
  follows is untouched, so a write failure propagates. Two exceptions are
  caught there, not one: the hand-written `fromJson`s parse *and* cast, so
  a `TypeError` is the same "not the shape I was promised" a
  `FormatException` is.
  The two overrides (`LabelsRecordHandler`, `DevicesRecordHandler`) adopt an
  id before calling `super` and need no change: the gateway's transaction
  rolls their adoption back.
- `RecordGateway._handlerFor`'s `StateError` keeps its throw and loses its
  "until that exists it is loud" comment: a kind with no handler is a
  wiring bug that `requireComposed` catches at startup, not a poison
  record. The wire case is `fromWire`'s, and it is now held.

## 4. The freeze, both directions

In `SyncEngine`:

- `_applyAll` drops its `FormatException` catch. Before applying, it asks
  the ledger for the held record ids once per page; a snapshot whose record
  is held is **held too, not applied** — that is what keeps per-record
  order and the whole chain. `on UnreadableRecord` holds; nothing else is
  caught.
- `_frozenRecords` unions the ledger's held ids with the domain holds it
  already collects.
- `_forget` drops the record's held rows in the transaction that drops its
  other sync rows, so a tombstone does not leave a frozen ghost.

## 5. Replay

A new first step in `flush()`, before `_pullAll`: a repaired record must
land before newer versions of it arrive in the same pass.

```
for each held row, in seq order:
  skip if this record already failed earlier in this pass  // chain order
  content = transport.reopen(row.envelope, recordId: row.recordId)
  unreadable        -> restamp errorType + appVersion, block the record
  readable          -> gateway.receive(...)  // may throw UnreadableRecord
                       release(seq), rememberVersion(seq, clientChangeId)
```

Retrying every flush is what `ADR-0024` §7 asks for first, and it
subsumes the keyring trigger for free: a keyring change re-emits
`SyncActive`, and the next flush replays. The app version is recorded
because the report needs it, not because the retry is conditional on it.

`appVersion` is injected into `SyncEngine`. Its source is
`core/app_version.dart`, a `const` mirroring `pubspec.yaml`, asserted by a
test that reads `pubspec.yaml` — no `package_info_plus`. A plugin
dependency on every platform is not worth a diagnostic string, and the
drift the const risks is exactly what that test removes.

## 6. Observability

`SyncModule.quarantineDepth()` and `quarantinedRecords()`, alongside
`pendingChangeCount()`. Log on hold and on release, with record id, seq and
error type — never a message, for the reason above.

---

# Files to Modify

**New**

- `frontend/lib/sync/data/quarantined_records_table.dart`
- `frontend/lib/sync/data/quarantine_repository.dart`
- `frontend/lib/sync/domain/quarantined_record.dart` (+ `QuarantineDetail`)
- `frontend/lib/sync/domain/unreadable_record.dart`
- `frontend/lib/core/app_version.dart`
- `frontend/test/sync/quarantine_test.dart`
- `frontend/test/core/app_version_test.dart`

**Changed**

- `frontend/lib/sync/domain/sync_transport.dart` — `RemoteContent`,
  `reopen`
- `frontend/lib/sync/domain/http_sync_transport.dart` — `_readable` returns
  the failure
- `frontend/lib/sync/domain/mock_sync_transport.dart` — the same shape
- `frontend/lib/sync/domain/sync_engine.dart` — replay, hold, freeze,
  forget
- `frontend/lib/sync/domain/record_payload.dart`,
  `record_kind.dart`, `record_handler.dart`, `record_gateway.dart` — the
  typed unreadable
- `frontend/lib/sync/sync_module.dart` — wiring, readable state
- `frontend/lib/database/app_database.dart` — the table
- `frontend/test/sync/sync_engine_test.dart`,
  `http_sync_transport_test.dart`, `record_gateway_test.dart`
- `doc/encryption.md`, `doc/architecture.md`,
  `frontend/doc/architecture.md`
- `doc/adr/0024-...md` — status to Accepted, built, with a revision note

---

# Task Checklist

- [ ] Table, repository and the two domain types; `AppDatabase` registers
      the table.
- [ ] `RemoteContent` sealed type; `HttpSyncTransport` returns unreadable
      payloads instead of dropping them; `reopen`; `MockSyncTransport`
      follows.
- [ ] `UnreadableRecord`; `RecordPayload.decode` and `RecordKind.fromWire`
      throw it; `RecordHandler.applyRecord` converts a read failure and
      leaves the write alone.
- [ ] `SyncEngine`: hold at both boundaries, hold a later version of a held
      record, no `FormatException` catch, union the freeze, forget on
      tombstone.
- [ ] Replay at the head of `flush()`, in seq order, stopping a record's
      chain at its first failure; restamp `errorType` and
      `failedInAppVersion`.
- [ ] `core/app_version.dart` plus the pubspec-consistency test; inject it.
- [ ] `SyncModule.quarantineDepth()` / `quarantinedRecords()`; hold and
      release logs carrying no message.
- [ ] Tests (below).
- [ ] Docs: `doc/encryption.md`'s quarantine paragraph, `doc/architecture.md`
      §Kinds and the biometric-lock bullet, `frontend/doc/architecture.md`'s
      "skipped with a warning" and "not built" passages, and the "nothing is
      dropped in v1" rule.
- [ ] `ADR-0024` to **Accepted, built** with a revision note; check
      `ADR-0018`, `ADR-0021`, `ADR-0023`, `ADR-0026`, `ADR-0028`,
      `ADR-0030` still read true where they name the skip.
- [ ] `fvm flutter analyze` clean, `fvm flutter test` green.

## Tests

- A payload this build cannot open is held, not skipped, and the cursor
  still advances.
- It applies on a later pass once `reopen` succeeds — the locked-keyring
  case, and the whole point.
- A payload that decodes but whose kind is unknown is held.
- A later version of a held record is held rather than applied, and both
  rows survive: the chain, not the newest.
- A queued outbox row for a held record does not go out, and does once the
  hold clears.
- A write failure mid-apply aborts the flush, quarantines nothing, and
  leaves no partial rows (this covers the atomicity criterion).
- A tombstone for a held record clears its held rows.
- The detail carries record id, seq, kind, app version and error type, and
  no test fixture's plaintext appears in it.

---

# Risks

- **A `FormatException` from a path nobody converted now aborts the
  flush**, where it used to skip. That is the intended direction — `ADR-0024`
  §5 — but it turns an unnoticed decoder bug into a stalled sync. The three
  read seams above are the only places a payload is parsed; check that
  claim while implementing rather than assuming it.
- **`RemoteSnapshot` gaining a sealed content type touches every test that
  builds one.** Mechanical, but it is most of the diff's noise; do it in
  one step before the behaviour changes so the two are reviewable apart.
- **The ledger can grow unboundedly** for a record type this build will
  never understand. Accepted by the ADR, mitigated by depth being readable.
  Do not add a cap here — it would be the drop rule this task deliberately
  does not write.
- **Replay before pull lengthens the flush.** One `reopen` per held row per
  tick, no network. Fine at the depths this app produces; if it ever is not,
  the fix is a trigger-driven replay, not a timer.
