# Commit

```
feat(sync): reconcile a device the server signed out

A device coming back from an inactivity sign-out holds notes the account
deleted meanwhile, and its tombstones were collected without it. Absence
from a complete re-read of the log is the only evidence left, so that is
what it uses: the records it knows the account had, minus the records the
re-read delivered, are gone and go. An edit it never delivered for one of
them becomes a note of its own, because pushing it under the old id would
undo a delete nothing could correct again.

The re-read is what made this possible. It no longer re-applies versions
this device has already applied, so it stops overwriting the undelivered
edits it used to — which is why a device with work outstanding had to keep
its pull position, and why it no longer does.

The record's kind joins `record_heads`, local schema only: a deletion
found by absence carries no tombstone, so nothing else says which feature
owns the record, and dropping it has to be that feature's answer rather
than sync's guess.

Implements ADR-0013's resurrection filtering and lifts ADR-0003's
exception.
```

# Summary

`B006` made a rejoining device re-read the account's log, and refused to do it
for the device that most needed it: one still holding work. Re-reading
rewrote the tables a queued snapshot was assembled from, so that device would
have displayed its last pushed version while the account held the newer one it
was about to push.

That rewrite turned out to be avoidable rather than a cost to be repaired. A
version at or below a record's head is where the local tables came from, so
re-applying it says nothing new and only destroys what has not been delivered
yet. The re-read now leaves those alone — and, for the same reason, leaves
alone a tombstone for a record with rows still in the outbox, which would drop
the edit along with the record.

What is left is a set difference, run between the pull and the push on a
reading that reached the end: the records `record_heads` says the account had,
minus the records the re-read delivered. What remains the account deleted
while this device was signed out, and the tombstone that would have said so
was collected without it — so those records go. Most carry nothing; the ones
carrying an undelivered edit have it kept as a note of its own under a new id
first, unless that edit was itself a trashing, which agrees with the account
and is dropped with it. A record this device has never seen on the server is
not in the subtraction at all: it is a note made here, and it pushes. The user
is told once, with a count, and never by a modal.

# Changes

## The mark, and where it cannot go

- `core/database/key_value_table.dart` — `rejoinReconciliationKey`, beside the
  cursor it accompanies.
- `auth/domain/local_account_data.dart`, `auth/data/database_local_account_data.dart`
  — `markRejoinReconciliation()`, written with **the account it is for**.
- `auth/domain/auth_service.dart` — `_rejoinAfterSignOut` marks instead of
  skipping; the pull position goes either way.
- `sync/data/sync_repository.dart` — `rejoinNeedsReconciling()` answers true
  only while the mark still names the account this database is bound to, and
  `forgetRejoinReconciliation()` ends the pass. Enrolling elsewhere empties
  every table before binding, so the row cannot normally survive an account
  switch; the comparison is there because this pass re-creates notes and hands
  them to the push, which is not a thing to do on a probability.

## The re-read

- `sync/domain/sync_engine.dart` — `_pullAll` takes `reReading`, starts at
  position zero on every attempt while the mark stands, reports whether it
  *drained*, and collects the records the account still holds. `_applyAll`
  passes over what `_leftToTheRejoinPass` names: a version at or below its
  record's head, and a tombstone for a record with rows in the outbox.
- A rejoining device pushes nothing until a read reaches the end. The
  no-advance rail means a page never arrived, and an edit released on that
  could resurrect a note the device cannot yet see is gone.
- `RecordGateway.flushAll()` takes every snapshot still owed before the read,
  so the branch being classified is entirely in the outbox rather than partly
  in the debounce buffer.

## The pass

- `sync/domain/rejoin_reconciler.dart` *(new)* — the subtraction and nothing
  else. It asks the domain about what is left, drops what the domain says it
  is finished with, and clears the mark; all of it in one transaction, so a
  process ending inside it leaves the mark standing and the next re-read runs
  it again.
- `sync/data/record_heads_table.dart` — a `kind` column. Per row the table was
  already a version pointer; read as a set it is now the account's contents as
  this device last knew them, and a record found missing that way has no
  tombstone and so nothing else to say which feature owns it.
- `sync/domain/deleted_record.dart` *(new)* — a record the account no longer
  has, the version both sides last agreed on, and the branch this device never
  delivered **if there is one**. Null is the ordinary case: most deleted
  records are notes this device had only read.
- `RecordHandler.resolveDeleted` returns **the records it is finished with**,
  and the default returns none. That is what keeps a labels or settings record
  missing from the log from being dropped — only a note is ever deleted
  outright, and `purgeable` is where a domain says so. Sync never names a
  kind: it groups by the kind on the record's head and asks through the
  gateway.
- `NoteService.resolveDeleted` lets go of every note it is handed, writing the
  copies through B010's `_writeConflictCopy` first — fresh id, root version,
  `forkedFrom` naming the dead record, `Conflicted copy:` title — and skipping
  a branch that is itself a trash.

## The notice

- `notes/domain/note_copy_notice.dart` *(new)* — one notice type for both
  causes a copy has, carrying the copies it produced. `NoteService.conflictCopies`
  became `copyNotices`.
- The notes list shows the sentence for the cause, counts rather than
  repeating itself, and offers "Open copy" only when there is one to open.

# Tests

- `fvm flutter analyze` — clean.
- `fvm flutter test` against a real backend (`docker compose up --build -d`,
  `--dart-define=KEEPCLONE_SERVER_URL=http://localhost:8080`) —
  **470 passed, none skipped**. The stack was stopped afterwards.

`test/sync/rejoin_reconciliation_test.dart` *(new, 17 cases)* builds the
situation with a fake server that pages, can stall its cursor, and can drop a
connection mid-read: a deleted note's edit comes back as a new note and its
old id is never pushed; the copy is a root naming what it was restored from;
one notice with a count for two notes; a deleted note nobody edited dropped
without a notice; a trash edit dropped; an edit still in the debounce buffer
taken with the record; a note the account still has pushed as it stands; a
note made offline pushed rather than re-created; the device showing the
version it is about to push; a newer sibling version still applying; a label
set not dropped for being absent, with and without work outstanding; the mark
cleared after one pass; nothing pushed until the log can be read whole; an
interrupted re-read starting over; and a mark naming another account ignored.

`test/integration/live_backend_sync_test.dart` gained the scenario end to end
against the real server — one device edits a note offline, another purges it,
the first is signed out, re-enrols, and comes back with its text as a new note
while the old id stays dead — and its "keeps its place" case was rewritten,
since that is the behaviour this task removes.

`test/auth/auth_service_test.dart` and `database_local_account_data_test.dart`
cover the mark: set when work is outstanding, absent on a first enrolment,
never set when a different account takes the device, and ignored when it names
one.

# Documentation

- **ADR-0013** → `Accepted, revised, built`, with a revision recording that the
  restore happens rather than being offered, and why: asking would put a modal
  in front of someone who just signed back in, over a choice the decision has
  already made either way. It also records the trash-edit rule, the evidence
  the re-read is, and the scope this pass covers.
- **ADR-0003** — a revision saying the exception its 2026-08-09 entry called
  temporary is gone, and naming the mechanism that made it safe.
- **ADR-0027** — a revision: the copy path has a third caller, and the notice
  carries a cause and a count.
- `doc/architecture.md` — the rejoin paragraphs and Resurrection.
- `frontend/doc/architecture.md` — the mark, the three things around the
  reconciler that are load-bearing and not in it, the notice, and the "what's
  not here" entry that still called deletion unbuilt.

# Follow-up

- **The subtraction trusts `record_heads` against the account.** A record
  with a head that a complete re-read does not deliver is deleted locally, so
  a server that lost rows — a restore from an old backup, say — is read as a
  wave of deletions rather than as a fault. That is the accepted cost of
  absence being the only evidence a purge leaves, and teaching the client to
  tell "deleted" from "missing" is exactly what a tombstone does and a purge
  removes. Decided 2026-08-12 to leave it and say so instead: `doc/recovery.md`
  now has a "What if I lose the server?" section, and `F045` is the answer —
  a backup the user holds, outside the wire protocol and owing it nothing.
- **A restored note is titled `Conflicted copy:`**, because the acceptance
  criteria asked for it to be marked the way `B010` marks a copy. It reads
  oddly for a note with nothing to conflict with any more; `F013` owns the
  surface where both kinds of copy are reviewed, and a truer title belongs
  with it. Recorded there, with where the title would have to be chosen, and
  `F013` now depends on this task.
- **The pass runs at most once per sign-out.** If the account deletes a note
  between the re-read and a later flush, the ordinary tombstone path handles
  it — but an edit queued in that window is subject to the same race every
  device has, not to this one.
