# Collect the blobs no note references any more

# Abstract

Without reclaim, an account that fills up can never get back under

# Context

Detaching an image or purging the note holding it leaves its blob stored
and referenced by nothing. Only the client can see which hashes a document
references, so the client identifies orphans and the server executes -
the same division of labour as note deletion (ADR-0014 r4, ADR-0013).

**This became load-bearing rather than deferrable** when the maintainer
required a server-side account size for quotas: with a ceiling in place, an
account that reaches it could never get back under. "Never delete blobs"
was considered and rejected for exactly that.

## The server half is already built

`F068` shipped it, and this task adds nothing to `backend/`:

```text
GET  /attachment/blobs            the stored set, (hash, size), keyset-paged
POST /attachment/blobs:collect    the proposal, carrying observed_seq
rail 3  AccountSequence.hasAdvancedSince - a compare-and-swap that also
        holds the account against allocating a seq for the transaction
rail 4  AttachmentProperties.collectionGracePeriod, 1h, per deployment
tests   backend/src/test/kotlin/.../attachment/BlobCollectionTest.kt, 8 cases
```

So the grace window's value and its configurability are answered in
shipped code. What is missing is the client: the reference set, rails 1
and 2, the cadence, and the self-heal.

## How a device finds an orphan

The mechanism is cheaper than it looks, and it is why no attachment
management screen is needed:

```text
reference set   every note record the device pulled carries its own
                `attachments` list (F078), and locally that is a real
                relation (`note_attachments`). Notes are capped at 1 MiB
                and every device pulls every record, so a caught-up device
                knows the COMPLETE reference set having downloaded zero
                blob bytes.
stored set      F068 lists (hash, size) for the account. Listing hashes
                and byte counts reads nothing.
orphans         stored set - reference set
missing         reference set - stored set, which is the self-heal
```

## The rails

Each closes a different race. Rails 1-4 were derived against concrete
failures in the 2026-09-10 session; the fifth came out of preparation on
2026-09-11 and is recorded in ADR-0014 with them.

1. **The device's pull came back empty.** It has seen everything the server
   has, so its reference set is not merely local.
2. **It holds no quarantined or held records.** An unreadable record's
   hashes are invisible and would look orphaned (ADR-0024, ADR-0030). A
   *trashed* note is fine - it still carries its list and is restorable.
3. **The proposal carries the account's observed `seq`, and the server
   refuses if `accounts.last_seq` has moved.** A drained pull's cursor *is*
   `accounts.last_seq`: `SyncService.pull` skips to the high-water mark on
   any page below the page size, and `maxSeq` reads that column.
4. **The server refuses a blob younger than a grace window.** Rail 3 cannot
   see an upload, because a blob upload consumes no `seq`. This is the rail
   that covers a sibling that has uploaded a blob and not yet pushed the
   note referencing it.
5. **The outbox is empty.** A queued row is a payload frozen at flush time,
   so a device that attaches a blob and detaches it again holds a row
   naming a hash its domain tables no longer name - and collecting that
   hash would push a reference to a blob no sibling can fetch. Reading the
   queued payloads instead was considered and rejected: the gate is already
   the most intricate seam in the client, and abstaining costs nothing,
   because an outbox is empty within seconds of a flush.

**Making an upload consume a `seq` was considered and rejected**: `pull`'s
cursor would chase a head that no row ever reaches, and
`KeyMaterialService` reads `lastSeq > 0` as "this account has records", so
an upload would make a note-less account look populated.

**The residual race heals rather than losing data.** A device that uploads,
goes offline past the window, and pushes afterwards finds its blob
collected - and re-uploads it from the pinned local copy `F069` keeps. The
cost is a round trip, not an image.

## When it runs

Once per app run, on the first flush whose preconditions hold, and every
24 hours after that; plus a control on the sync screen that reclaims now.
The rails gate the **proposal** only - the self-heal runs on every sweep,
because re-uploading a blob is never destructive and the device most
likely to have lost one is the device in an odd state.

Split out of `F015` on 2026-09-10, which holds the full session record.

# Goal

Give an account a way to get its storage back, automatically and without
the user managing anything, and without a rail that could delete a blob a
sibling device still needs.

# Acceptance Criteria

- A device that is caught up, holds nothing unreadable and has an empty
  outbox proposes the blobs its reference set does not name, and the
  server deletes them.
- A device that is behind, that holds a quarantined record, that holds a
  version under a live editor, or that has anything in its outbox,
  proposes nothing.
- A proposal naming a stale `observed_seq` is refused, the blobs survive,
  and the device loses nothing by it.
- A blob the server names in `kept` is left alone rather than treated as a
  failure.
- A blob referenced only by a trashed note survives; purging that note
  releases it.
- A device whose note references a blob the server no longer has
  re-uploads it, and does so even when the rails stop it proposing.
- The sweep runs once per app run and every 24 hours after that, and not
  on every five-second flush.
- The sync screen says when this device last reclaimed storage and what it
  freed, and offers a control that reclaims now.
- Nothing the server does here requires reading a blob or a payload, and
  nothing in `backend/` changes.
- ADR-0014 is revised from a design into a description of what was built -
  it is `built: none` today - and records the fifth rail.
  `doc/architecture/wire-contract.md` and
  `doc/architecture/scope-and-limits.md` stop listing attachments as
  designed-not-built, and `frontend/doc/architecture/attachments.md` stops
  saying nothing sweeps.

# Evidence

- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - "Garbage
  collection": the client decides, the server executes
- `doc/adr/0013-deletion-via-tombstone-and-purge.md` - the division of
  labour this mirrors
- `doc/adr/0024-unapplicable-records-are-quarantined.md` and
  `doc/adr/0030-versions-arriving-under-a-live-editor.md` - the records
  rail 2 exists for
- `backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt`
  - `collect`, holding rails 3 and 4
- `backend/src/test/kotlin/com/keepclone/backend/attachment/BlobCollectionTest.kt`
  - the server half, already covered
- `frontend/lib/sync/domain/blob_store.dart` - `returnToPending`, written
  by `F069` with no caller yet
- `frontend/lib/notes/data/note_attachments_table.dart` - the relation the
  reference set is a query over
- `F015` - the preparation session this was split out of
