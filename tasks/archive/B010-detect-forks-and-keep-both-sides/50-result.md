# Commit

```
feat(sync): detect concurrent-edit forks and keep both sides

Every payload names the version its edit started from, every device
tracks each record's head, and a queued row based on a version the
account has moved past no longer pushes as that record's newest. A
forked note keeps both sides: the pulled version stays the note and
the local branch becomes a conflict copy.

Implements ADR-0027. The check lives in the push path until the outbox
gate seam exists (ADR-0028, F043).
```

# Summary

Pull-before-push did not protect the outbox. A queued snapshot is a payload
frozen at flush time; a pull landing afterwards updated the domain tables and
left the frozen row untouched, so a device that edited offline pushed its
stale version as the record's newest — and, because that push was contiguous
with its own cursor, never applied it back. One device showed one version,
every other device showed the other, until the next edit from anywhere.

This closes it as ADR-0027 decided. A version now names its causal parent,
a device remembers where each record is, and the push path refuses to
release a row whose parent is neither one of this device's own queued
change ids nor the record's head. What happens next is the owning domain's:
notes keep both sides, the merged kinds rebuild, settings proceeds.

# Changes

## Backend — the wire gains one field

- `SnapshotsRepository.Snapshot` and both read queries carry
  `client_change_id`; `SyncService` maps it into `RemoteSnapshotDto`. Both
  paths share one row mapper and one DTO mapper, because a record must apply
  identically whether it arrived by cursor scan or by id, and a field added
  to one and forgotten in the other would break exactly that.
- It is the idempotency key the pusher already minted and the server already
  deduplicates on, so handing it back reveals nothing new — and without it a
  client cannot map a payload's parent onto a version it has seen.

## Frontend — causality

- **`record_heads`** (new): one row per record, for every kind — the `seq`
  and change id of the newest version this device knows the server holds.
  Written from both directions, and monotone on `seq` so a record fetched by
  id cannot move a head backwards. Deliberately not folded into
  `pending_snapshot_purges`, which is a ledger of owed deletes for two kinds.
- **`parent_change_id`** in the payload envelope beside `kind`, stamped by
  `SnapshotQueue` at assembly and mirrored onto the outbox row so the check
  need not re-open a note-sized payload. `RecordAssembler` now hands back the
  payload as a map rather than encoded JSON, which is what leaves room for
  the queue to add it.

## Frontend — the check and the resolution

- **`SyncEngine._released`** holds back rows whose parent is no longer their
  record's head. **A fork is resolved per record, not per row**: an offline
  stretch leaves a chain, only its first row is a fork by ADR-0027's rule,
  and pushing the rest would put the local branch on the account's record
  anyway. The whole branch leaves the outbox and the domain is handed its
  newest payload.
- **`RecordHandler.resolveFork`** is abstract, no default — a fork costs each
  kind something different, and a kind added later must not inherit an
  answer. Notes keep both; labels and devices `markDirty` and let re-assembly
  supersede the frozen row; settings pushes as it stands.
- **`NoteService.keepBoth`** materializes the copy: a fresh id, the user's own
  `updatedAt`, a `Conflicted copy:` title, `forkedFrom` naming the record and
  the shared base, no rank, and a root version. The resolution and the drop
  of the branch commit together.
- **The inbound side** applies a version whose parent is not the head it
  supersedes — `seq` order is the wire contract — and reports it. Only for a
  version that actually moves the head forward, or every bootstrap would
  trip it: `records:fetch` applies the newest version and the cursor scan
  then delivers the same one again.
- **The notice** is a `SnackBar` on the notes list with an "Open copy"
  action, fed by a broadcast stream off `NoteService`. Never a modal:
  keep-both is automatic and already durable, so there is nothing to decide.

# Tests

- `fvm flutter analyze` — clean.
- `fvm flutter test` — **352 passed, 8 skipped**. The skips are
  `test/integration/live_backend_sync_test.dart`, which skips itself with no
  server on `:8080`.
- `./gradlew test` — **BUILD SUCCESSFUL** (Testcontainers against real
  Postgres).

Six new engine tests, named after the behaviour:

- the account keeps its version and this device keeps its own (D1/D2, end to
  end against a fake server that allocates sequences the way the real one
  does)
- the copy is a root that names what it forked from
- chained offline edits of one note are not a conflict
- a forked label set is rebuilt rather than pushed
- a forked settings record goes out as it stands
- a version superseding one it does not name is applied and reported

Two backend API tests (`a pulled version says which change it was pushed
as`, and the same for fetch-by-id) and one `smoke_test.py` check.

# Documentation

- **ADR-0027** → `Accepted, revised, built`, with a revision recording the
  sentence its rule was missing: a chain's later rows are linear and must
  still not push, so resolution is per record and the domain gets the
  branch's newest payload. It also notes the two implementation choices that
  are not decisions — the inline check pending F043, and the separate head
  table.
- **ADR-0030** — decision 4's mechanism was wrong and building this found it.
  It said the note's queued rows change *address* to the copy; those payloads
  carry the note's own title and no `forkedFrom`, so the copy would reach
  siblings unmarked while this device held a marked one. Corrected to match
  what the gate does, with a revision saying why.
- `doc/architecture.md` — the parent, the heads, per-record resolution, the
  inbound anomaly; the "not built yet" list re-scoped to what is genuinely
  left.
- `frontend/doc/architecture.md` — the same from the client's side, plus
  `record_heads` in the persistence table and why it is not the purge ledger.
- `backend/doc/architecture.md` — why reads hand back `client_change_id`.
- `doc/security.md` needed no change: it already asserts that the causal
  parent and fork provenance stay inside the ciphertext, and they do.

# Follow-up

- **F043** lifts the check into the outbox gate proper, alongside
  `rejected-permanently` and `frozen-by-inbound-hold`, and makes push atomic
  per record (ADR-0028). Nothing here should survive that move unchanged
  except the rule itself.
- **U001** is unblocked: keep-both now exists as a domain method, which is
  what it was waiting for.
- **F013** owns the review surface — comparing the two sides, merging by
  hand, collapsing back to one — and recovering the overwritten side of an
  *inbound* fork, which today is reported and nothing more.
- The conflict notice fires from inside the resolution's transaction, so it
  is emitted a moment before that transaction commits. Harmless as things
  stand — the SnackBar renders a frame later — but worth knowing if anything
  ever acts on that stream synchronously.
