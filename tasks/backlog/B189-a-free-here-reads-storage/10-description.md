# Let a free made on this device end the account-full wait on the same pass

# Abstract

On a full account the core reads `GET /account/storage` at most once a
minute. A pass that has just deleted something on the server for this
device (an emptied trash's records, a removed picture's blob) does not
bring that read forward. So its own push step, a few requests later,
sends nothing, and what waits goes up only once the minute has passed.
The old client read the storage after every such free.

# Context

Found in `F144`'s preparation, 2026-09-27 (its `30-plan.md`: "No read
after a free on this device (the old client's `freed()`). It is a
finding, not this task", and its note on
`READ_WHILE_FULL_EVERY_MILLIS`'s doc).

```yaml
read at 4f4693cf:
core/crates/keepclone-sync/src/push.rs:
  21-24   READ_WHILE_FULL_EVERY_MILLIS = 60_000, documented as "how
          often a full account's storage is read while nothing frees
          room on this device" - nothing on this device makes the read
          due; F144 rewrites the sentence and drops that claim
  48-68   push(): full, and last_storage_read younger than a minute ->
          push_done, nothing read, nothing sent
core/crates/keepclone-sync/src/transfer.rs:
  453-458 start_blob_deletes: the deletes this device owes, first in
          a pass (ADR-0014 §5)
  484-502 blob_delete_answered: settles the debt; the storage state is
          not touched
core/crates/keepclone-sync/src/pass.rs:
  453-493 start_record_deletes / record_delete_answered: a tombstoned
          record's DELETE, then the pull; the storage state is not
          touched
the pass's order: blob deletes -> record deletes -> pull -> push
core/crates/keepclone-sync/src/engine.rs:389
  last_storage_read: Option<i64>; None = a read is due
old client (reference, frontend/ frozen):
  frontend/lib/sync/domain/sync_engine.dart:197
    if (await _deliverBlobDeletes() > 0) await _storage.freed();
  frontend/lib/sync/domain/sync_engine.dart:227
    purged versions or records -> _storage.freed()
  frontend/lib/sync/domain/account_storage.dart:137-143
    freed(): while full, read now, "so the same flush's push sees the
    room"
```

**The person's story.** The account is full; the app says to empty
the trash or remove pictures. They empty the trash. The trash empties
at once on the device, the next pass deletes the records on the
server, and then the edits that were waiting still do not go up, and
the "account full" state stands, for up to a minute, although the
person did exactly what the app asked.

**Why after `F144`.** `F144` adds the engine method that forgets
`last_storage_read` (its V4: a tap makes the read due) and rewrites
the constant's doc. A free here is the same forgetting, reached from
the delete answers instead of a command; this task reuses that method
and adds the free to the doc `F144` leaves, rather than editing the
same lines twice.

**Google Keep** has no storage cap on notes, so the old client is the
reference here, as for `F144`.

## Open questions

- **Which frees count.** A blob delete and a record delete answered by
  the server, surely. A checkpoint that replaces a note's versions
  (the old client's "purged versions") also frees room; whether the
  core's checkpoint path should forget the read too is to be read at
  the line.
- **Once per pass or per delete.** Forgetting the read once when the
  first delete settles is enough for the push step, which reads at
  most once; the transfer pass's 507 read (`storage_request`) shares
  the stamp and may want the same.

# Goal

On a full account, a pass that delivered a delete this device owed
reads the account's storage before its push step, so room the person
made here is used on the same pass.

# Acceptance Criteria

- Full, last read 10 s ago, a record delete owed and room after it: one
  pass sends the delete, reads the storage, leaves the full state and
  pushes what was waiting (a `keepclone-sync` test with the fake
  server; the clock does not move).
- The same with a blob delete owed.
- Full, nothing owed to delete, last read 10 s ago: no storage read
  (the floor holds; `server_states.rs` unchanged).
- A pass on an account that is not full reads no storage for a delete.
- `READ_WHILE_FULL_EVERY_MILLIS`'s doc and `core/doc/architecture/
  sync.md` say what brings the read forward: a tap (`F144`) and a free
  made here.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F144`'s `30-plan.md` (its note on the constant's doc; Boundaries:
  "No read after a free on this device"), 2026-09-27
- `push.rs:21-68`, `transfer.rs:453-502`, `pass.rs:453-493`,
  `engine.rs:389` at `4f4693cf`
- `frontend/lib/sync/domain/sync_engine.dart:197, 227`,
  `frontend/lib/sync/domain/account_storage.dart:137-143`
- ADR-0028 §3 (room is learnt from the storage figures), ADR-0035 r2
  (the read's floor)
