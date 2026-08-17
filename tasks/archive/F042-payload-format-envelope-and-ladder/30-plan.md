# Analysis

Dormant machinery with a hard shipping constraint: the stamp and the
ladder must be in the first release or they protect nothing. All rungs
are decided in ADR-0026; the only moving part is how the read-only rung
freezes the outbox before F043 exists.

Depends on T015 (registry carries per-kind generation + decoders) and
B003 (the hold rung is its ledger). Runs after B010 in the milestone
order; coordinate the `RecordPayload` edits — B010 adds `parentChangeId`,
this task adds the format triple — whichever lands second rebases
trivially.

# Implementation Strategy

Envelope fields first (write side, all stamped 1), then the ladder
function with exhaustive tests against hand-built future payloads, then
the two degraded rungs wired to quarantine and outbox-freeze, then the
devices-record generation field.

# Files to Modify

- `frontend/lib/sync/domain/record_payload.dart` — the triple, validation.
- `frontend/lib/sync/data/snapshot_queue.dart` — stamp on assembly.
- T015's registry — supported generation per kind; ladder call at routing.
- B003's quarantine surface — from-the-future hold marker.
- ~~`frontend/lib/sync/domain/devices_snapshot.dart` + assembler — the
  generation field.~~ Withdrawn with ADR-0026 §6.
- `test/sync/` — ladder rung tests, round-trip test, hold/freeze tests.

# Task Checklist

- [x] Envelope triple on every written payload; fail-closed decode.
- [x] Ladder function, one place, exhaustively tested.
- [x] Hold rung → B003 ledger, marked from-the-future.
- [x] Read-only rung → outbox frozen for that record.
- [x] Round-trip of unknown fields proven by test.
- [~] Devices record carries supported generation — built, then withdrawn
      with ADR-0026 §6.
- [x] `fvm flutter analyze` / `fvm flutter test` green.

# Risks

- **Ordering with B010/F043.** Three tasks touch `RecordPayload` and the
  outbox; the milestone order (B010 → F042 → F043) is the rebase order.
- **Round-trip vs generated JSON classes.** `json_serializable` drops
  unknown keys by default; the payload codecs may need to carry the raw
  map alongside typed fields. Contained in the codec layer; do not let it
  leak into domain types.

  *Resolved:* no domain type changed. The unknown fields are kept in
  sync's own `applied_record_formats` and merged back at assembly, and
  "unknown" is measured against a `payloadFields` set each handler
  declares — a diff against what this build would assemble was rejected,
  because it resurrects fields a writer deliberately dropped.
