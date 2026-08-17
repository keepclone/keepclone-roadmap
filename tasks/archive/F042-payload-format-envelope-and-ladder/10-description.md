# Stamp the payload format envelope and implement the reader ladder

# Abstract

A payload from another app generation is decoded by guesswork

# Context

Devices on one account run different app versions as a steady state, and
today a payload carries nothing that says which generation wrote it. A
reader either decodes it or throws — there is no way to distinguish "from
a newer app, hold and wait for the upgrade" from "corrupt, report a bug",
no way for a newer writer to tell older readers what they may safely do,
and unknown fields are silently dropped on the next whole-snapshot write.

ADR-0026 decides the mechanism: `format`, `minRead`, `minWrite` beside
`kind` inside the encrypted payload, required from the first release,
starting at `format: 1`, fail closed. A reader resolves each record to one
of four rungs — native, edit-with-round-trip, read-only, hold — and
round-tripping unknown fields is the standing rule, vetoed per record by
the writer raising `minWrite`. No bulk migration exists: decoders upcast
old generations at read, records rewrite on next edit.

This must ship in the first release: an app without the ladder can only
fail-closed-hold everything from the future, and an app without the stamp
leaves "absent" ambiguous forever. It belongs before the editor, trash and
import work mint more records, for B005's reason.

# Goal

Every payload written carries the ADR-0026 envelope, and every payload
read resolves through the ladder — with the hold rung landing in B003's
quarantine and the read-only rung freezing that record's outbox — so a
future generation bump degrades every older reader deliberately instead
of corruptingly.

# Acceptance Criteria

- Every assembled payload carries `format: 1`, `minRead: 1`,
  `minWrite: 1` beside `kind`.
- A payload with a missing or malformed envelope is held (B003's ledger),
  never guessed at or skipped.
- The ladder comparison lives once, in sync; per-kind decoders are
  registered through the T015 registry with the generation they support.
- `format > supported` with `minRead > supported` → held, marked as
  from-the-future (distinct from corrupt).
- `minRead <= supported < minWrite` → applied read-only; the record's
  outbox rows are frozen (F043's reason vocabulary once it lands).
- `minWrite <= supported < format` → applied; unknown payload fields
  survive read → edit → write byte-for-byte, proven by a round-trip test.
- ~~Each device writes its supported generation into its own devices-record
  entry; a sibling's newer generation is readable state for F001 to warn
  from.~~ **Withdrawn 2026-08-12, with ADR-0026 §6.** It was built and
  removed in this task: a device's entry exists only once that device has
  been named and nothing names one, so the channel would be silent on most
  accounts, and making it fire by naming at enrolment would put the settings
  record at `seq` 1 on every account — trading `doc/security.md`'s
  settings-identification residual for advance notice the hold already
  gives. The hold is the warning; F001 presents it.
- The generation and its bump rules are documented in
  `doc/architecture.md`'s wire section (done in the ADR pass; verify they
  match what is built).
- `fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- `doc/adr/0026-payload-format-versioning.md` — the decision, argued with
  the user 2026-08-09.
- `frontend/lib/sync/domain/record_payload.dart` — the envelope today:
  `kind` only, unknown kind throws.
- `doc/adr/0024-unapplicable-records-are-quarantined.md` — the hold the
  bottom rung reuses; retry-on-upgrade already specified there.
