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

## What the page specifies (doc/architecture/sync-loop.md, at a556344)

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
  RecordRow carries delivered_version: set by an import or an ack
  (apply.rs:515-540), never on a note made here and not yet stored, nor
  on a copy a fork made (fork.rs:192-197) - the core's record_heads
backend (at a556344):
  SnapshotsRepository.purgeDeliveredTombstones deletes the tombstone
  row; nothing of the id is left. SyncService.push: "A tombstone
  already collected refuses nothing" - B116's record_deleted refusal
  does not reach this case, and the push is stored as a new record
  (TombstoneCollectionTest: "after collection a push is stored")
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

## Settled in preparation (defaults, open to veto)

- **Notes only.** `ADR-0013`'s 2026-08-12 entry: for any other kind an
  absence is not a deletion to act on (`ADR-0027` §3); a labels or
  devices record the settings do not point at is already merged and
  taken off by `account_records.rs` every pass.
- **"The account had it" = `delivered_version` set.** A note made here
  and not yet stored, and a copy a fork made, have none, so they push.
- **A dead note goes the way a tombstone takes it**: the same step
  `apply_tombstone` runs (the copy, `deleted_elsewhere`, the picture
  deletes, the forget), counted as received like a tombstone.
- **What the shell says**: nothing for a note that owed nothing, as a
  tombstone says nothing and as Keep shows a deleted note: it is not
  there. A copy is told by its `deleted_elsewhere` notice, one per
  copy, as `B088` tells it.
- **Nothing is pushed while a note awaits the re-read** (`ADR-0013`'s
  2026-08-12 entry, `ADR-0003`'s of the same date).
- **No wire change.** The log re-read from 0 delivers every live
  record's rows; absence is the evidence (`ADR-0013`).

## For the maintainer: where the mark lives

The old client's mark was one key-value row, and while it stood the
pull restarted at 0 each time, because a resumed re-read would call
everything it had skipped deleted (`ADR-0003`'s 2026-08-12 entry). The
plan recommends a mark per note instead, cleared by each page that
delivers a row of it, so a re-read resumed after an interruption is as
whole as one read at once; that needs migration 0007 and a revision of
`ADR-0003`'s mechanism sentence. `30-plan.md` draws both.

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
  offline on the device stays and pushes. Red at a556344.
- The same with an owed edit on A: the edit is a new note, ranked
  first, with a `deleted_elsewhere` notice, and the server never holds
  a row under A's id again. A trashed A owing an edit leaves no copy
  (r5).
- A pull interrupted before the end forgets nothing and pushes
  nothing; the next pull that drains does both (a test).
- A note whose rows the re-read delivered but did not import (held in
  the quarantine, or waiting on history) stays.
- A `live_convergence.rs` case against a stack of one's own (the purge
  collected server-side) shows the first two.
- `rejoin.rs`' doc comment, `doc/architecture/sync-loop.md`'s section,
  `doc/architecture/deletion.md`, `doc/architecture/scope-and-limits.md`,
  `core/doc/architecture/account.md` and `core/doc/architecture/sync.md`
  say what the core does; the "specified by the Dart client" and "no
  reconciler" sentences go.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `doc/architecture/sync-loop.md:231-245` (at a556344)
- `core/crates/keepclone-sync/src/rejoin.rs:9-33`,
  `core/crates/keepclone-core/src/enrolment.rs:389-392`
- `frontend/lib/sync/domain/rejoin_reconciler.dart` (the old client's
  reconciler), `frontend/lib/notes/domain/note_service.dart:237-242`
- `ADR-0013` (the 2026-08-19 and 2026-09-24 entries), `ADR-0003`
- `F117`'s `30-plan.md`, step 11 and the Analysis row for
  `sync-loop.md:244`
