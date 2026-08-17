# Result

## Commit

```text
feat(sync): stamp the payload format envelope and read through the ladder

Every payload written carries format, min_read and min_write beside kind,
and every payload read resolves to one of ADR-0026's four rungs against
the generation its kind's decoders support. The hold rung lands in the
quarantine ledger as newer-payload-generation, distinct from corrupt; the
read-only rung applies the record and freezes its outbox rows; the edit
rung carries the writer's unknown fields through the next edit unchanged.
A missing or malformed envelope is held rather than guessed at.
```

## Summary

ADR-0026 was accepted and unbuilt. A payload carried only `kind`, so a
reader either decoded it or threw: there was no way to tell "from a newer
app, wait for the upgrade" from "corrupt, report a bug", no way for a newer
writer to tell older readers what they may safely do, and unknown fields
were dropped on the next whole-snapshot write.

The envelope now declares its generation, the ladder decides what may be
done with it, and the two degraded rungs cost something real: a held record
that names its own remedy, and a frozen outbox for a record this build may
read and not rewrite. It is dormant at generation 1 by design — the ladder
never fires until the first bump — which is exactly why it had to ship
before more records exist to retrofit.

## Changes

**The envelope and the ladder** — `sync/domain/payload_format.dart` (new).
`payloadGeneration` is the one project-wide integer, currently 1.
`PayloadFormat` reads the triple and fails closed: an absent field, a value
that is not a generation, or bounds that contradict each other are
`malformed-envelope`. `rungFor` is the whole ladder, in one comparison.

**Reading** — `RecordPayload.decode` now carries a `PayloadFormat`, read
after the kind so a malformed-envelope hold can still name what it was.
`RecordGateway.receive` resolves the rung before the domain is asked
anything and throws `newer-payload-generation` on the hold rung, which is
an ordinary `UnreadableRecord` and so reuses B003's ledger and its
retry-on-upgrade unchanged.

**The registry carries the per-kind half** — `RecordHandler` gains
`supportedGeneration` (the `M` of the ladder) and `payloadFields` (what the
round-trip rule measures "unknown" against). Both abstract, for the reason
`fetchedWhen` is. All four kinds declare generation 1.

**Remembering what could not be represented** — `applied_record_formats`
(new table), sparse: a row only where a version declared a `min_write` this
build cannot meet or carried fields no domain understood. `SyncEngine`
writes it beside the record head; `_frozenRecords` gained it as a third
reason a queued row stays put, beside the quarantine ledger and the
domains.

**Writing** — `SnapshotQueue.flush` stamps the envelope and merges the
carried fields back in, ordered carried → domain → stamp so the domain wins
over a stale carry and the stamp wins over everything. The four snapshots'
`encode()` go through the same stamp, so the one API that produces a whole
wire payload cannot produce one every reader would hold.

**ADR-0026 §6 withdrawn, not built** — the devices-record announcement was
implemented, reviewed, and removed in the same task. A device's entry exists
only once that device has been named and nothing names one, so the channel
would be silent on most accounts; making it fire by naming at enrolment
would put the settings record at `seq` 1 everywhere, trading
`doc/security.md`'s settings-identification residual for advance notice the
hold already gives. §6 is struck with the reasoning kept, and the revision
is recorded in the ADR. The hold is the warning.

## Tests

`fvm flutter analyze` clean. `fvm flutter test`: **412 passing, 8 skipped**
(the live-backend integration tests, which skip themselves with no backend
at `localhost:8080`).

New, in `test/sync/payload_format_test.dart`: the envelope is required and
read exactly (absent field, non-generation value, contradictory bounds);
the ladder resolves every rung, including a table over every reader
generation of one record; every kind's assembled payload carries the stamp;
no kind assembles a field it has not declared; a from-the-future record is
held and is distinguishable from a corrupt one; a held envelope is kept
whole; a build whose decoders caught up applies the same payload; a
read-only record is shown and never pushed while an unbarred one still
pushes; unknown fields survive read → edit → write byte-for-byte and are
dropped when a later version drops them.

Two existing tests changed because the contract did: the broken-note and
unknown-kind fixtures now carry a valid envelope, so each still tests its
own failure rather than the new one. The devices-record tests written for
the announcement went with the announcement.

## Documentation

- `doc/adr/0026-payload-format-versioning.md` and the ADR index:
  `Accepted, unbuilt` → `Accepted, revised, built (client)`. §1–§5 and §7
  are unchanged; §6 is struck with its reasoning kept and the withdrawal
  argued in a dated Revisions entry. Checked rather than assumed that
  nothing else depends on it: ADR-0018, ADR-0023, ADR-0024, ADR-0027 and
  ADR-0029 all reference this ADR's ladder, envelope or hold, none of
  which moved.
- `doc/architecture.md`: the wire section now names the wire spelling
  (`min_read`/`min_write`, matching `parent_change_id`) and describes the
  four rungs; the "not built yet" entry narrows to ADR-0029's handshake and
  F001's surface.
- `frontend/doc/architecture.md`: what the ladder does on both sides, the
  new table in the persistence list and why it is sparse, and
  `_frozenRecords` corrected to three reasons.
- `doc/security.md` already described these fields correctly and needed no
  change: they are inside the ciphertext, and the generation is deliberately
  not in the API header.

## Follow-up

- **F043 absorbs the freeze.** The read-only rung is the third reason a
  queued row stays put and it is inline in `_pushQueued`, exactly where the
  other two are. The outbox gate is where all three get a typed reason;
  `rejected-permanently` is still the one nothing produces yet.
- **F001 owes the whole message, and now it is the only one.** With §6
  withdrawn, `newer-payload-generation` in the quarantine ledger is the
  single channel that tells a user to update a device. It is
  distinguishable from a corrupt hold and named per record; nothing
  presents it yet.
- **Naming a device at enrolment is now an open UX question**, and it is
  no longer this decision's to answer. It would give the devices screen
  real names instead of blanks — and it would carry the settings-record
  cost described above, so it needs its own security argument if anyone
  wants it.
- **Found in passing, not fixed:** `sync_codec_test.dart`'s "a tampered
  ciphertext is refused" is flaky at roughly 1 run in 64. It tampers by
  replacing the ciphertext's first base64 character with `A`, which changes
  nothing when the character already is `A`. Unrelated to this task;
  reproduced before and after these changes.
