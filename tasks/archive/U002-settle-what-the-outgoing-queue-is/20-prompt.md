# Execution Prompt

Read `10-description.md` first: this prompt assumes its context, its
decision and its evidence, and does not repeat them. The decision is
settled — do not reopen it.

---

Two changes in one pass, both in `frontend/`.

**1. Turn the outgoing queue into an outbox.** Delete queue rows on ack
instead of flipping `synced`, and drop the `synced` column with every filter
on it — once rows die on ack, every remaining row is unsent by construction.
Keep `_forget`'s deletion of a purged note's queued rows and say why it is
there. Replace the durable-log language in
`frontend/doc/architecture.md` and in the table's doc comment with the
outbox rule and the reason for it: no reader, no requirement, and ADR-0021
already describes the queue this way.

**2. Name the sync types after what they are.** `RecordVersions` becomes
`PendingSnapshotPurges` (`RecordVersionRow` → `PendingSnapshotPurgeRow`),
in a file renamed to match. `rememberVersion` → `trackServerVersion`,
`supersededVersions` → `purgeableSeqs`, `forgetVersions` →
`forgetPurgedSeqs`. `SnapshotRecord` → `QueuedSnapshot`, which pairs it
with `RemoteSnapshot` in the same file and stops it colliding with
`recordId`'s meaning of "record". Leave `RecordKind.keepsOnlyNewestVersion`
alone. Give both tables doc comments that distinguish them: one is what this
device owes the server, the other is what it owes the server a delete of.

`schemaVersion` stays 1 — `app_database.dart` documents that there is no
install worth migrating, so fold the shape change in rather than adding a
migration step.

Regenerate with `fvm dart run build_runner build --delete-conflicting-outputs`.
Run `fvm flutter analyze` and `fvm flutter test`; both must be clean before
the task is done.
