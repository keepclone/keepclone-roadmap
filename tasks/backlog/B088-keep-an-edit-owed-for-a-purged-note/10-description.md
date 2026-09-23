# Keep an edit owed for a note purged elsewhere, as ADR-0013 says

# Abstract

A pulled tombstone forgets its record whole, so an edit this device owed
for a note purged elsewhere is dropped silently; ADR-0013 r4 and
ADR-0027 r5 say it becomes a copy, and the person is told.

# Context

```yaml
core/crates/keepclone-sync/src/:
  pass.rs:1-24,99-126   pull (4) runs before seal (8)
  apply.rs:85-98        tombstone: queue_deletes_of_note, forget_record
  store.rs:271-286      forget_record: record row, outbox, quarantine
  fork.rs:52-57,79-117  owed (due_at or outbox rows); keep_as_copy
frontend/lib/sync/domain/sync_engine.dart:416,457-477  (read-only)
```

`forget_record` drops the record row too, so an unsealed (`due_at`)
edit goes as well as a sealed one. The old client kept an owed edit
only on the rejoin re-read (`resolveDeleted`, cause `deleted_elsewhere`)
and dropped it on an ordinary pull; the core loses both: **v2, before
`F117`**. Found preparing `T056`. Shape, not decided: **(a)** fork on
arrival in `apply_pulled` from the stored document, or **(b)** defer the
tombstone past the seal and fork after it, as the old client did.
Either way the copy owns its pictures before `queue_deletes_of_note`,
and `reseal_shared_pictures` (fork.rs:144) has no reset note to read.
Open: the cause. `copy_words.dart`'s "away too long" is false here; a
truthful one is a new `NoticeCause`, a message change. Open: a copy of
an owed edit to a trashed note, trashed or not (an owed trashing alone
is dropped, ADR-0013's 2026-08-12 revision).

# Goal

An owed edit survives a pulled tombstone as a copy, with its notice.

# Acceptance Criteria

- Red first: a device owing an edit (sealed, and unsealed) pulls a
  tombstone; a new note forked from the purged one holds its text, and
  a notice names it.
- An owed edit that only trashes the note leaves nothing.
- The copy's pictures open after the original's are deleted.

# Evidence

The lines above at `d9e1a58`; ADR-0027's 2026-08-21 revision names this
loss ("dropped outright when the tombstone arrived").
