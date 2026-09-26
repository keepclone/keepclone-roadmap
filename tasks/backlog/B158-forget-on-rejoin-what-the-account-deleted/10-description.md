# Forget on rejoin what the account deleted while this device was away

# Abstract

A device the server signed out keeps its notes, so it can rejoin without
losing unsent work (`ADR-0003`). Rejoining puts its pull position back
to zero and re-reads the log. But the log it re-reads no longer mentions
a note the account purged while the device was away: the tombstone that
announced the purge is collected once every device still in step has
passed it, and a signed-out device is not one of those. So absence is
the only evidence, and the core does not act on absence. The purged note
stays on this device; worse, an edit this device still owes for it is
pushed under the old id, and the server, holding nothing of that id any
more, takes it as a note, which brings the deleted note back on every
device.

# Context

## What the page specifies (doc/architecture/sync-loop.md, at ebeff18)

"A device that rejoins starts the log over" (lines 234-245):
enrolling into the account the local database is already bound to means
the device was signed out; the server dropped its cursor; tombstones
above its position may have been collected, and no later pull would
mention the records they deleted. The forgotten position, the re-read
and **the reconciliation of what it did not mention** (`ADR-0013`) are
"specified by the Dart client's `frontend/lib/sync/` and are not in the
core's engine". Line 231-232: "A device that finds a purge by absence,
after a rejoin, is the next section's and is not built."

## What the old client did (frontend/, v1: F012, B006)

```yaml
frontend/lib/sync/domain/rejoin_reconciler.dart:
  after a COMPLETE re-read (a durable mark, rejoinReconciliationKey,
  survives an interrupted pull), a set difference: the records this
  device knows the account had (record_heads) minus the records the
  re-read delivered = what the account deleted
  - a record this device never saw on the account (created offline) is
    not in it: it pushes
  - each dead record goes to its owning domain, with the edit this
    device still owed for it; notes keep that edit as a note of its own,
    ranked first (ADR-0013 r4, the promise B088 keeps for a tombstone
    that does arrive), then every trace of the record is forgotten
  - one transaction, so a process ending inside it re-runs it
```

## What the core does

```yaml
core/crates/keepclone-core/src/enrolment.rs:389-392:
  bound to this account -> keepclone_sync::rejoin
core/crates/keepclone-sync/src/rejoin.rs:9-33:
  cursor to 0, last_pull_at cleared, SignedOut forgotten; "Nothing
  stored is touched ... there is no reconciler here and no list of what
  to compare" - true of a record the re-read delivers again (ADR-0040's
  idempotent merge), not of one it never mentions
core/crates/keepclone-sync/src/store.rs:36-60:
  RecordRow carries delivered_version and created_here, the inputs the
  set difference needs ("the account had it")
```

## Placement: v2.0, before F117

A v2 feature the old client shipped (the rule: nothing the old client
had is dropped), and the failure is a deleted note coming back on every
device, which `ADR-0013` exists to prevent. Reached by a device revoked
or idle past the threshold, then rejoined, after a purge whose tombstone
was collected meanwhile (`U003`: the backend now collects for an
account whose devices all passed).

## Neighbours

- `B088` (done): the owed edit kept when a tombstone does arrive; the
  copy made here follows the same rule.
- `F145` (v4): a signed-out device removing what it holds; the other
  choice at the same screen.
- `F151`: the pull pass this reconciliation runs at the end of.
- `F117`: its plan (step 11) asked for this rejoin to be checked
  against the board; this is the task it finds.

## Open questions

- What the shell says when notes go (the old client logged it; Keep
  shows nothing, a deleted note simply is not there).
- Whether the mark that asks for the reconciliation lives in the cursor
  row or its own.

# Goal

After a rejoin and one complete re-read of the log, every record this
device knows the account had and the re-read did not deliver is
forgotten, and an edit this device still owed for one of them comes
back as a note of its own, ranked first, as `ADR-0013` r4 says; no push
brings a purged note back.

# Acceptance Criteria

- A core test: a device holding notes A and B, signed out; A purged on
  the account and its tombstone collected; the device rejoins and
  pulls to the end: A is gone from the device, B stays, a note created
  offline on the device stays and pushes. Red at ebeff18.
- The same with an owed edit on A: the edit is a new note, ranked
  first, and nothing is pushed under A's id.
- A pull interrupted before the end reconciles nothing; the next
  complete one does (a test).
- A `live_sync` case against the wire (the purge collected server-side)
  shows the same.
- `rejoin.rs`' doc comment, `doc/architecture/sync-loop.md`'s section
  and `core/doc/architecture/sync.md` say what the core does; the
  "specified by the Dart client" sentence goes.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `doc/architecture/sync-loop.md:231-245` (at ebeff18)
- `core/crates/keepclone-sync/src/rejoin.rs:9-33`,
  `core/crates/keepclone-core/src/enrolment.rs:389-392`
- `frontend/lib/sync/domain/rejoin_reconciler.dart` (the old client's
  reconciler), `frontend/lib/notes/domain/note_service.dart:237-242`
- `ADR-0013` (the 2026-08-19 and 2026-09-24 entries), `ADR-0003`
- `F117`'s `30-plan.md`, step 11 and the Analysis row for
  `sync-loop.md:244`
