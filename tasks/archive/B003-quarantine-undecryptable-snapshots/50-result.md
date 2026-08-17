# Commit

```
fix(sync): hold what cannot be applied instead of advancing past it

A payload this device could not open was logged and dropped while the
cursor moved past it, so a device that was merely locked lost the record
permanently; and an apply that failed with anything but a FormatException
propagated, replaying the same page on every tick and leaving the outbox
undrained behind it.

Both boundaries now hold the version in a quarantine keyed by seq, with
the record frozen in both directions until the hold clears. Every flush
retries what is held before it pulls, so a keyring arriving or a version
being installed repairs the account with nothing to press. A failure to
write still aborts the flush: a full disk is a broken device, not a
poison record.

Implements ADR-0024. Task B003.
```

# Summary

`ADR-0024` in full, at both failure boundaries.

**Decode.** `HttpSyncTransport` no longer decides that an envelope it cannot
open is not worth returning. A pulled snapshot carries a sealed
`RemoteContent` — `ReadableContent` or `UnreadableContent` — so the failure
crosses the boundary as a value and the compiler carries the case that used
to be a silent `continue`.

**Apply.** A failure to *read* a payload raises `UnreadableRecord` and the
version is held; anything the *write* raises propagates and aborts the
flush. The line is drawn inside `RecordHandler`: `readPayload` wraps
`jsonToPayload`, which is the only place a payload is parsed, so the catch
never had to widen to `catch (_)`.

**The ledger** is `quarantined_records`, keyed by `seq`, holding the
envelope exactly as it arrived — for both boundaries, so decode and apply
share one replay path and nothing new lands plaintext at rest. It keeps the
whole chain of a frozen record's versions, and a record with anything held
is frozen inbound (later versions are held, not applied) and outbound (its
queued rows leave no batch).

**Retry** runs at the head of every flush, before the pull, in `seq` order,
stopping a record's chain at its first failure. It costs one
`SyncTransport.reopen` per held version and no network, which is why "the
next flush" subsumes the keyring and upgrade triggers `ADR-0024` §7 lists.

Two rules the decision left open were settled in preparation and are now
written down: **nothing is dropped** — a foreign format is indistinguishable
from a build that has not shipped, so a hold is retried forever and
observable depth is the mitigation — and **only a constant naming the
failure is ever stored or logged**, because `FormatException` prints its
`source` and this app's own `parseRecordTime` puts the offending field into
its `message`.

No UI. Depth and a payload-free detail list are readable state on
`SyncModule`; the indicator is `F001`'s and the typed hold-reason vocabulary
is `F043`'s.

# Changes

**New**

- `sync/data/quarantined_records_table.dart`, `quarantine_repository.dart` —
  the ledger, rows and queries only.
- `sync/domain/quarantined_record.dart` — `QuarantinedRecord` (carries the
  envelope, for replay) and `QuarantineDetail` (no field that could carry a
  payload, for reporting). Two types so the rule holds by construction.
- `sync/domain/unreadable_record.dart` — the typed throw and the constants.
- `core/app_version.dart` — a `const` mirroring `pubspec.yaml`, asserted by
  a test rather than read through a plugin.

**Changed**

- `sync/domain/sync_transport.dart` — `RemoteContent`; `RemoteSnapshot.content`
  replaces `contentJson`; `reopen`.
- `http_sync_transport.dart` — `_received` hands on what it cannot open;
  `_open` is shared by arrival and retry.
- `sync_engine.dart` — `_replayHeld`, `_applyOrHold`, `_hold`, the frozen-set
  walk in `_applyAll`, the ledger in `_frozenRecords`, held rows dropped in
  `_forget`.
- `record_payload.dart`, `record_kind.dart` — the envelope's two read
  failures are `UnreadableRecord`, not `FormatException`.
- `record_handler.dart` — `readPayload`; `applyRecord` goes through it.
- `record_gateway.dart` — `_handlerFor` is documented as the wiring bug it
  is; the record from a newer build is held before it gets there.
- `sync_module.dart`, `app.dart`, `app_database.dart` — wiring, and
  `quarantineDepth()` / `quarantinedRecords()`.

The `RemoteSnapshot` reshape is most of the diff's line count and none of
its behaviour.

# Tests

`fvm flutter analyze` — clean.
`fvm flutter test` — **385 passed, 8 skipped**; the 8 skip themselves with
no backend, so they were run separately against one started with
`docker compose up -d --build`: **8 passed** against a real server with real
ciphertext, and the stack was torn down again.

New, in `test/sync/quarantine_test.dart` (12):

- a payload this device cannot open is held, and the cursor still advances;
- it applies on a later pass once the key arrives;
- a kind a later release added is held, with no kind recorded;
- a payload its own domain cannot read is held, with the kind recorded;
- two locked versions are held as two rows — the chain, not the newest;
- a *readable* version behind a held one is held too;
- the chain replays in order once the hold clears (the note ends at the
  later version, which is what proves the order);
- a queued row for a held record leaves no batch, and goes out once the hold
  clears;
- a tombstone releases what was held;
- a write that fails aborts the flush, holds nothing, and leaves nothing
  half applied (which is also `ADR-0024` §1's test);
- the report names record, seq, error type and app version, and no payload
  text appears in it.

Updated: `record_gateway_test.dart` (the placeholder that asserted the old
"names B003" message is now two tests — held for a foreign kind, loud for an
unregistered one), `http_sync_transport_test.dart` (the dropped payload is
now handed on; `reopen` is covered), and the fixtures that build a
`RemoteSnapshot` or a `SyncEngine`.

# Documentation

- `doc/adr/0024` → **Accepted, revised, built**, with a revision recording
  what was built and the two rules above; index updated.
- `doc/adr/0023` — the sentence placing the unknown-kind hold at the
  registry now names where it actually happens (`RecordKind.fromWire`), and
  what reaching the registry with no handler therefore means.
- `doc/adr/0028` — a revision saying its third reason now has a mechanism
  (inline), and what is still left for the gate.
- `doc/architecture.md` — §Kinds no longer describes the skip; the sync loop
  gained the replay step; the gate paragraph names both sources of
  `frozen-by-inbound-hold`; the biometric-lock bullet says its prerequisite
  is met.
- `doc/encryption.md` — the quarantine paragraph describes what is built.
- `frontend/doc/architecture.md` — the transport, the read/write split, the
  new table and why it sits with sync's rather than the domain's, the replay
  and the "nothing is dropped" rule, and a "things that bit us" entry for
  Dart exceptions quoting the payload.

# Follow-up

- `F042` — the payload-format ladder lands its hold rung in this ledger.
- `F043` — the outbox gate turns these two inline filters into typed
  reasons, and is what lets the UI say "your edit is waiting".
- `F001` — the indicator that reads `quarantineDepth()`.
- `F031` — the biometric lock no longer waits on anything here.
- Nothing is surfaced to the user yet: a stuck quarantine is visible only to
  a caller of the two module methods. That is deliberate and is `F001`'s.
