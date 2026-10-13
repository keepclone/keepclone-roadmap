# Send what is waiting as soon as this device frees room on a full account

# Abstract

When the account is full, the app checks the server's storage at most
once a minute. A sync run that has just freed room itself, by deleting
an emptied trash's notes or a removed picture, still waits out that
minute before checking again, so what is waiting to be sent goes up only
once the minute has passed. The old client checked the storage right
after every such deletion.

# Context

Found in `F144`'s preparation, 2026-09-27 (its `30-plan.md`: "No read
after a free on this device (the old client's `freed()`). It is a
finding, not this task", and its note on
`READ_WHILE_FULL_EVERY_MILLIS`'s doc).

```yaml
read at a3fd0a86:
core/crates/keepclone-sync/src/push.rs:
  21-26   READ_WHILE_FULL_EVERY_MILLIS = 60_000; its doc names the tap
          (F144) as the one thing that makes the read due at once
  50-69   push(): full, and last_storage_read younger than a minute ->
          push_done, nothing read, nothing sent
  370     read_storage_on_next_push(): F144's forget; last_storage_read
          = None, so the next push on a full account reads
core/crates/keepclone-sync/src/transfer.rs:
  672     start_blob_deletes: the deletes this device owes, first in a
          pass (ADR-0014 §5)
  713-737 blob_delete_answered: settles the debt; the storage state is
          not touched
core/crates/keepclone-sync/src/pass.rs:
  679-738 start_record_deletes / record_delete_answered: a record's
          DELETE; the storage state is not touched
the pass's order: blob deletes -> record deletes -> the deleted notes'
  blob deletes -> pull -> ... -> push (steps 2, 3, 10)
core/crates/keepclone-sync/src/engine.rs:437
  last_storage_read: Option<i64>, process memory; None = a read is due
old client (reference, frontend/ frozen):
  frontend/lib/sync/domain/sync_engine.dart:197
    if (await _deliverBlobDeletes() > 0) await _storage.freed();
  frontend/lib/sync/domain/sync_engine.dart:227
    purged versions or records -> _storage.freed()
  frontend/lib/sync/domain/account_storage.dart:137-143
    freed(): while full, read now, "so the same flush's push sees the
    room"
```

**The person's story.** The account is full; the app says "Empty the
trash, or remove some pictures." They empty the trash. The trash
empties at once on the device, the next pass deletes the notes on the
server, and then the edits that were waiting still do not go up, and
the "out of storage" headline stands, for up to a minute, although the
person did exactly what the app asked.

**Why after `F144`.** `F144` added the engine method that forgets
`last_storage_read` (its V4: a tap makes the read due). A free here is
the same forgetting, reached from the delete answers instead of a
command.

**Google Keep** has no storage cap on notes, so the old client is the
reference here, as for `F144`.

Decided (defaults taken in preparation, open to veto in `30-plan.md`):

- **Which frees count.** A record delete or a blob delete that the
  server answered 2xx. A refusal frees nothing and does not count. A
  checkpoint stored on a full account does not count: the fold that
  makes it runs only after a read that found no room, so counting it
  would read again on every pass while the person types.
- **Once per pass, not per delete.** The forget is idempotent: however
  many deletes a pass makes, its push reads once. It belongs to no one
  pass: a pass that ends before its push leaves the read due for the
  next one.

# Goal

On a full account, a pass that delivered a delete this device owed
reads the account's storage at its push step, whatever the minute's
floor says, so room the person made here is used on the same pass.

# Acceptance Criteria

- Full, last read 10 s ago, a record delete owed and room after it: one
  pass sends the delete, reads the storage once, leaves the full state
  and stores what was waiting, without the clock reaching the minute.
- The same with a picture's delete owed.
- A pass that sends several deletes reads the storage once.
- A delete the server refused (`record_changed`) does not bring the
  read forward.
- A pass whose delete was taken but which ended before its push leaves
  the read due: the next pass reads, inside the minute.
- Full, nothing owed to delete, last read 10 s ago: no storage read
  (the floor holds; `server_states.rs` unchanged).
- A pass on an account that is not full reads no storage for a delete.
- Through the application API: emptying the trash on a full account,
  then a due `SyncPass` inside the minute, leaves the full state and
  stores what waited.
- `READ_WHILE_FULL_EVERY_MILLIS`'s doc, `read_storage_on_next_push`'s
  doc, `core/doc/architecture/sync.md` and
  `doc/architecture/sync-loop.md` say what brings the read forward: a
  tap (`F144`) and a delete this device made that the server took.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F144`'s `30-plan.md` (Boundaries: "No read after a free on this
  device"), 2026-09-27
- `push.rs:21-69, 370`, `transfer.rs:672-737`, `pass.rs:679-738`,
  `engine.rs:437` at `a3fd0a86`
- `frontend/lib/sync/domain/sync_engine.dart:197, 227`,
  `frontend/lib/sync/domain/account_storage.dart:137-143`
- ADR-0028 §3 (room is learnt from the storage figures), ADR-0035 r2
  (a full account frees when the person frees it: purges and blob
  deletes) and §4 (the ceiling never refuses those calls)
