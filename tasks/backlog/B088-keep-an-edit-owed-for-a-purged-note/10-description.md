# Keep an edit owed for a note purged elsewhere, as ADR-0013 says

# Abstract

A pulled tombstone forgets its record whole, so an edit this device owed
for a note purged elsewhere is dropped without a word. ADR-0013 r4 says
it comes back as a note of its own and the person is told. The core
makes that copy, with a notice of a new cause, and the shell words it.

# Context

```yaml
core/crates/keepclone-sync/src/:
  pass.rs:112-121       pull (4) runs before seal (8)
  apply.rs:85-98        tombstone: queue_deletes_of_note, forget_record
  store.rs:271-286      forget_record: record row, outbox, quarantine
  fork.rs:52-57,79-117  owed (due_at or outbox rows); keep_as_copy
core/crates/keepclone-core/src/application/:
  messages.rs:1313-1318 NoticeCause { Horizon } — one cause
  rows.rs:144-154       a cause string this build does not know is in
                        no list
mobile/lib/sync/copy_words.dart   every sentence says "away too long"
frontend/lib/sync/domain/sync_engine.dart:416,457-477  (read-only)
```

`forget_record` drops the record row too, so an unsealed (`due_at`)
edit goes as well as a sealed one, and so does whatever an open editor
had typed. The old client kept an owed edit only on the rejoin re-read
(`_leftToTheRejoinPass`, cause `deleted_elsewhere`) and dropped it on an
ordinary pull; the core loses both: **v2, before `F117`**. Found
preparing `T056`.

ADR-0013 r4 (a preference, the maintainer's): "an edit for a purged
note is re-created as a note of its own and the user is told". Its
body: the content survives and "only the server-side version history is
gone, which is what the user asked to delete"; its 2026-08-12 revision:
an edit that is itself a trashing is dropped. The copy's cause `horizon`, and every sentence the shell
says about a copy ("away too long"), would be false here, so the notice
gets a cause of its own: a message change.

# Goal

An edit this device owed for a note purged elsewhere survives the
tombstone as a note of its own, and the person is told why.

# Acceptance Criteria

- Red first: a device owing an edit of a note — sealed, unsealed, and
  typed in a note an editor holds open — pulls that note's tombstone.
  Afterwards it holds a new note with its text, `copy_cause`
  `deleted_elsewhere`, `forked_from` the purged id, ranked first; a
  notice with `NoticeCause::DeletedElsewhere` names both ids.
- The tombstone still wins for the note itself: no record, outbox or
  quarantine row of it is left, and nothing is pushed under its id.
- No copy and no notice when nothing is owed, or when this device holds
  the note in its trash.
- The copy holds the note's state and none of its history.
- The copy's first row is a checkpoint of its own record, and a second
  device pulls it and reads the text.
- Every picture the copy shows opens after the purged note's pictures
  are deleted; one this device has no bytes or no key for is left off
  (D020's rule).
- A tombstone for an account record behaves as today.
- The shell's banner and copy review say what happened for this cause;
  the horizon sentences are unchanged.

# Evidence

The lines above at `d02135f`; ADR-0027's 2026-08-21 revision names this
loss ("dropped outright when the tombstone arrived").
