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

## How a device finds an orphan

The mechanism is cheaper than it looks, and it is why no manual management
screen is needed:

```text
reference set   every note record the device pulled carries its own
                `attachments` list (F070). Notes are capped at 1 MiB and
                every device pulls every record, so a caught-up device
                knows the COMPLETE reference set having downloaded zero
                blob bytes.
stored set      F068 lists (hash, size) for the account. Listing hashes
                and byte counts reads nothing.
orphans         stored set - reference set
```

## The four rails

Each closes a different race. They were derived against concrete failures
in the 2026-09-10 session and none is redundant:

1. **The device's pull came back empty.** It has seen everything the server
   has, so its reference set is not merely local.
2. **It holds no quarantined or held records.** An unreadable record's
   hashes are invisible and would look orphaned (ADR-0024, ADR-0030). A
   *trashed* note is fine - it still carries its list and is restorable.
3. **The proposal carries the account's observed `seq`, and the server
   refuses if `accounts.last_seq` has moved.** This is B022's check at
   account scope; `SnapshotsRepository.maxSeq` already reads the value. It
   closes the gap between the pull and the proposal exactly, where an age
   window would only have covered it probabilistically.
4. **The server refuses a blob younger than a grace window.** Rail 3 cannot
   see an upload, because a blob upload consumes no `seq`. This is the rail
   that covers a sibling that has uploaded a blob and not yet pushed the
   note referencing it.

**Making an upload consume a `seq` was considered and rejected**: `pull`'s
cursor would chase a head that no row ever reaches, and
`KeyMaterialService` reads `lastSeq > 0` as "this account has records", so
an upload would make a note-less account look populated.

**The residual race heals rather than losing data.** A device that uploads,
goes offline past the window, and pushes afterwards finds its blob
collected - and re-uploads it from the pinned local copy `F069` keeps. The
cost is a round trip, not an image.

Split out of `F015` on 2026-09-10, which holds the full session record.

# Goal

Give an account a way to get its storage back, automatically and without
the user managing anything, and without a rail that could delete a blob a
sibling device still needs.

# Acceptance Criteria

- A device that is caught up and holds nothing unreadable proposes the
  blobs its reference set does not name, and the server deletes them.
- A device that is behind, or that holds a quarantined or held record,
  proposes nothing.
- A proposal naming a stale `observed_seq` is refused, and the blobs
  survive.
- A blob younger than the grace window is not deleted, whoever proposes it.
- A blob referenced only by a trashed note survives; purging that note
  releases it.
- A device whose held note references a blob the server no longer has
  re-uploads it, and the note then pushes.
- Nothing the server does here requires reading a blob or a payload.
- ADR-0014 is revised from a design into a description of what was built -
  it is `built: none` today, and this is the last of the foundation to
  land. `doc/architecture/wire-contract.md` and
  `doc/architecture/scope-and-limits.md` stop listing attachments as
  designed-not-built.

# Open Questions

- **The grace window's value**, and whether it is configurable per
  deployment.
- **When the sweep runs** - alongside the existing daily maintenance pass
  that already collects tombstones, or on the client's own schedule.

# Evidence

- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - "Garbage
  collection": the client decides, the server executes
- `doc/adr/0013-deletion-via-tombstone-and-purge.md` - the division of
  labour this mirrors
- `doc/adr/0024-unapplicable-records-are-quarantined.md` and
  `doc/adr/0030-versions-arriving-under-a-live-editor.md` - the records
  rail 2 exists for
- `B022` - the expected-seq refusal, at record scope
- `backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:216`
  - `maxSeq`, which rail 3 compares against
- `backend/src/main/kotlin/com/keepclone/backend/sync/TombstoneCollector.kt`
  - the existing per-account sweep
- `F015` - the preparation session this was split out of
