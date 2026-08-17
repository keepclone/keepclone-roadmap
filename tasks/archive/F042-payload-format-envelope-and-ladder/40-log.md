# Execution Log

## 2026-08-12 — agent — context read, dependencies verified

Read `10-description.md`, `20-prompt.md`, `30-plan.md`,
`doc/adr/0026-payload-format-versioning.md`, and the sync layer as built:
`record_payload.dart`, `record_gateway.dart`, `record_handler.dart`,
`sync_engine.dart`, `snapshot_queue.dart`, `sync_repository.dart`, the
quarantine tables, and the four record handlers.

Dependencies: **T015 done**, **B003 done**. **F043 is still `ready`**, so
the read-only rung gets its own minimal freeze rather than the outbox
gate's reason vocabulary — the prompt's step 4 allows exactly this, and
`SyncEngine._released` already carries a note saying the two other reasons
move into F043 when it lands.

**Next:** design decisions, then implement in the plan's order.

## 2026-08-12 — agent — design decisions taken before writing code

Six decisions the plan left open, recorded because each has a discarded
alternative:

1. **Wire spelling is snake_case: `format`, `min_read`, `min_write`.**
   ADR-0026 names the fields in prose camelCase exactly as ADR-0027 names
   `parentChangeId`, whose wire key is `parent_change_id`. Every payload
   field in this client is snake_case; the ADRs describe fields, the wire
   spells them.

2. **The envelope is read after `kind`, not before.** Both orders fail
   closed, so the tie-breaker is what a held version can be *reported* as:
   `SyncEngine._kindOf` re-decodes a held payload to name its kind, and
   reading the envelope first would make every malformed-envelope hold
   report `kind: null`. Kind first keeps the bug report useful.

3. **Round-tripping needs a declared field set per kind.** The tempting
   implementation — carry every inbound key the assembled payload does not
   have — resurrects fields the writer deliberately dropped: a note
   restored from the trash assembles without `trashed_at`, and a blind
   diff would put it back. So `RecordHandler.payloadFields` declares what
   a kind understands, abstract and without a default, for the reason
   `fetchedWhen` is one.

4. **What could not be represented is remembered per record, in sync.**
   One sparse table, `applied_record_formats`: `min_write` and the
   unknown fields of the newest version applied, written only when there
   is something to remember and deleted when there is not. `min_write`
   rather than a frozen flag, so an app upgrade lifts the freeze by
   comparison instead of needing the record to arrive again.

5. **The read-only freeze is a third source in `_frozenRecords`**, beside
   the quarantine ledger and the domains. It is sync's own fact — the
   ladder lives in sync — and F043 absorbs all three.

6. **The stamp has one definition, `PayloadFormat.current`, and two
   callers**: `SnapshotQueue.flush`, which is where a payload becomes a
   row, and the four snapshots' `encode()`, which exist so a caller can
   produce a whole wire payload. Leaving `encode()` unstamped would leave
   an API whose output every reader holds.

**Next:** implement in the plan's order.

## 2026-08-12 — agent — implemented

Built in the plan's order. Three things the plan did not anticipate:

* **`heldInstead` and the format row.** A note held under a live editor is
  not applied, but the engine already moves its head and the record is
  frozen by the domain hold anyway. The format row is written on arrival
  with everything else, so the fields this build cannot read are not lost
  in the window the hold exists to survive.
* **The devices generation needed a local column.** Round-tripping covers
  fields this build does not know; `payload_generation` is one it does, so
  a sibling's has to be stored in `device_names` and written back, or this
  device drops it on its next rename. This device's own entry is stamped at
  assembly instead, so an upgrade announces itself without a rename.
  `DeviceNameService` therefore needed this installation's id, exposed as
  `AuthService.deviceId`.
* **`SyncRepository.unknownFieldsOf` was written and deleted.** The queue
  reads the carried fields directly, beside the parent it already resolves
  there; a second reader in the repository nobody called was duplication.

**Next:** tests.

## 2026-08-12 — agent — one planned test was wrong, and was replaced

Wrote "a held record applies after the app catches up" as: hold a
from-the-future version, then have the sibling write an older-barred one.
It failed, and correctly. The retry re-opens the *same stored envelope*,
so nothing about a later version can release it — and B003's rule that a
record's chain stops at its first failure holds the newer one behind it
too.

The premise was the error: an upgrade is a change in
`supportedGeneration`, and there is nothing else that moves a record off
the hold rung. Replaced with two tests that say that honestly — the held
envelope is kept whole and re-held rather than duplicated, and the same
payload applies through a gateway carrying a note handler whose decoders
are one generation further on.

**Next:** documentation.

## 2026-08-12 — agent — validated and documented

`fvm flutter analyze` clean; `fvm flutter test` 412 passing, 8 skipped
(live-backend tests, no server at `localhost:8080`).

One flaky failure appeared mid-run in `sync_codec_test.dart` and is not
this task's: "a tampered ciphertext is refused" tampers by replacing the
first base64 character with `A`, which is a no-op when it already is one —
about 1 run in 64. Reproduced before and after these changes, and recorded
in `50-result.md` rather than fixed here.

`fvm dart format` wants to reflow five files this task never touched;
those were left alone, and the two reflows it wanted inside files this
task did touch but in regions it did not were reverted, so the diff stays
about the change.

Documented: ADR-0026 and the index move to `Accepted, built (client)`, the
root architecture doc's wire section gains the wire spelling and the four
rungs and its "not built yet" entry narrows to ADR-0029, and the client
architecture doc gains what the ladder does on both sides plus the new
table.

**Next:** none — task moves to `review`.

## 2026-08-12 — agent — a follow-up was understated, and was corrected

Asked to explain the devices-announcement follow-up, checked whether a
device is ever named automatically. It is not: not at enrolment, not at
first launch, and the devices screen reads `_names[deviceId]` as nullable.
So a device with no entry is the **default** state, not an edge case, and
ADR-0026 §6's early warning is therefore silent on most accounts rather
than occasionally.

The build is unaffected — the ladder holds and reports either way; only the
advance notice is missing. But `50-result.md` framed it as "worth a task
only if the warning matters", which reads as rare. Rewritten to say it is a
real gap, why the cheap fix (minting the entry) trades it for the
settings-identification residual, and that the likely shape is naming a
device at enrolment rather than anything in the format machinery.

**Next:** none — still `review`.

## 2026-08-12 — agent — ADR-0026 §6 withdrawn, and its code removed

Put the fork to the user: name every device at enrolment so the warning
channel always works, or drop the channel. Explained the cost of the first
— naming marks the devices record dirty, which mints its id, which marks
*settings* dirty in the same transaction, so every account would push
settings at `seq` 1 or 2 and `doc/security.md`'s settings-identification
residual would go from "requires observing live traffic" to "readable from
a cold dump, retroactively, on every account at once".

**Decided: drop the channel.** Also rejected keeping the field for accounts
that do name devices — a warning that fires depending on whether the user
happened to rename something is non-deterministic in exactly the way that
made the enrolment option attractive, and it would leave a wire field whose
governing decision had been removed.

A v2 task was started for this and abandoned on the user's instruction:
F042 has not merged, so removing it here is one diff instead of ship-then-
delete.

Removed: `DeviceNameEntry.payloadGeneration` and `announcing`, the
`payload_generation` wire key, the `device_names` column, the stamp in
`DeviceNameService.snapshot()` and the `deviceId` it needed,
`AuthService.deviceId` (added for this and nothing else), `thisDevice` in
the test harness, and the announcement tests. `record_gateway_test`'s
devices assertion is back to `['name', 'updated_at']`.

**No generation bump.** Removing an optional field breaks no decoder, and
ADR-0026 bumps only for a change that does.

Documented in the same pass: §6 struck with its reasoning kept and the
withdrawal argued in a dated Revisions entry, ADR status and index row to
`Accepted, revised, built (client)`, the root wire section corrected to say
the hold is the only warning, and F042's own acceptance criterion, prompt
step and plan marked withdrawn rather than quietly dropped. Checked that no
other ADR leans on §6: ADR-0018, ADR-0023, ADR-0024, ADR-0027 and ADR-0029
reference the ladder, envelope or hold, none of which moved.

**Next:** none — still `review`.
