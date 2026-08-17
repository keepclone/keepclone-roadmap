# Execution Prompt

Read `10-description.md` for why, then `30-plan.md` for how. This prompt
assumes both and repeats neither. The behaviour is settled in
[ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md) and
the three design questions were settled with the user on 2026-08-12 — do
not reopen either.

---

Hold what cannot be applied, at both boundaries, and freeze the record in
both directions until the hold clears.

**Decode.** `HttpSyncTransport._readable` drops a payload it cannot open
while the cursor advances past it. Return the failure as a value instead
and hold the envelope, keyed by `seq` and record id.

**Apply.** A read failure — `RecordPayload.decode`, `RecordKind.fromWire`,
`RecordHandler.jsonToPayload` — is a poison record and goes to the same
ledger as a typed `UnreadableRecord`. Anything out of the write propagates
and aborts the flush: a full disk or a corrupt database is a broken device.
`SyncEngine._applyAll` loses its `FormatException` catch and never widens
to `catch (_)`.

**Freeze.** A later version of a held record is held rather than applied,
so per-record order survives and the whole chain is kept. Its queued outbox
rows do not go out — extend the union `SyncEngine._frozenRecords` already
builds; do not add a second mechanism. A tombstone for a held record clears
its held rows.

**Replay** at the head of `flush()`, before the pull, in `seq` order,
stopping a record's chain at its first failure. Every flush retries, which
covers the keyring trigger for free. Record the failing app version on the
row.

**Three things that are already done** — verify with a test, do not
rebuild: apply is atomic per record (`RecordGateway.receive` is one
transaction), the outbox has a freeze point, and every kind has a handler.

**Two traps.**

- Only the error *type* is ever stored or logged. `FormatException` prints
  its `source`, and `parseRecordTime` puts the offending payload field in
  its `message`.
- `ADR-0030`'s held note versions are a **different** hold with opposite
  release rules. Share nothing but the outbox freeze.

**Do not build UI.** Depth and a sanitized detail list are readable state
on `SyncModule`, beside `pendingChangeCount()`. The indicator is `F001`;
the typed hold-reason vocabulary is `F043`; the payload-generation ladder
is `F042`.

Update `doc/encryption.md`'s quarantine paragraph, `doc/architecture.md`
(§Kinds and the biometric-lock bullet) and `frontend/doc/architecture.md`,
all of which describe the skip as what is built, and write down the rule
that nothing is dropped in v1. Move `ADR-0024` to **Accepted, built** with
a revision note, and check the ADRs that name the skip still read true.

Run `fvm flutter analyze` and `fvm flutter test`. Both must be clean.
