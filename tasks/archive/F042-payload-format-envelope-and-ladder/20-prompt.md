# Execution Prompt

Read `10-description.md` and `doc/adr/0026-payload-format-versioning.md`
first; this prompt assumes both.

1. Extend `RecordPayload` with `format`, `minRead`, `minWrite` (ints,
   validated `minRead <= minWrite <= format`); encoding stamps
   `1, 1, 1`. Decode failure or absence routes to the hold path, never a
   default.
2. Put the ladder in one function — supported generation vs the three
   fields → `native | edit | readOnly | hold(fromFuture)` — and call it
   where records are routed (T015's seam). The registry entry carries the
   kind's supported generation; today all kinds are 1.
3. Hold rung: hand to B003's quarantine with a from-the-future marker so
   its retry-on-app-upgrade applies and the surface can say "update this
   device".
4. Read-only rung: apply, and freeze the record's outbox rows (use F043's
   held-reason if built; otherwise a minimal flag the gate later absorbs).
5. Edit rung: decoders keep unknown JSON fields and the encoders write
   them back unchanged. Prove with a test that injects an unknown field
   into a payload, applies it, edits the note, and finds the field in the
   next assembled payload.
6. ~~Devices record: add the supported generation to this device's entry
   (additive payload field — itself an exercise of the round-trip rule).~~
   Withdrawn with ADR-0026 §6 on 2026-08-12; see `10-description.md`.

**Vocabulary.** Say "domain tables" for the client's own tables: a
snapshot is assembled *from* them, and there is no local change log — the
head of `## Sync` in `frontend/doc/architecture.md` states it, and `D010`
swept `record_payload.dart` and `snapshot_queue.dart` before this. Keep
"materialize" for the inbound direction only, which for this task is the
read side the ladder gates: a payload turned into rows.

Everything is dormant at generation 1 by design; the tests simulate a
generation-2 record by hand-building payloads. Name tests after behavior.
Run `fvm flutter analyze` and `fvm flutter test`.
