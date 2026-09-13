# Plan: B032 — keep holding a held note

## Analysis

```yaml
hold_decision:  NoteService.holdIfEditing (note_service.dart ~548)
  today: >-
    returns false unless _openNotes has the note, then asks
    _gateway.hasPendingSnapshot (in memory: SnapshotQueue._dirty), then
    _held.hold, then _heldNotes.add. No transaction.
  called_by: >-
    NoteRecordHandler.heldInstead only, from RecordGateway.receive, which
    is not inside a transaction; on false, receive flushes the note's
    pending snapshot and applies in a transaction of its own
upsert: HeldNoteVersionRepository.hold (~23)
  today: >-
    heldFor then insertOnConflictUpdate, two statements; keeps the first
    supersedes and the newest payload. No transaction of its own.
release: NoteService._release(HeldNoteVersion held) (~625)
  today: >-
    takes a version read by its caller; inside one transaction:
    snapshot(local) → withdraw → _writeConflictCopy → _writeWholeNote(held)
    → _held.release; then _heldNotes.remove and the two announcements
  callers:
    - endSession (~491): _openNotes.remove, _discardIfEmpty, then, only
      if _heldNotes has the note, _held.heldFor outside the transaction
    - releaseHeldVersions (~605): _held.all() once, skips open notes,
      releases each row as read
  other_callers: none (grep of lib/ and test/)
launch: app.dart ~187, post-frame, unawaited; nothing sync runs waits on it
```

**Reproduced during preparation** with a throwaway test in
`editor_session_test.dart`'s scaffolding (deleted again): session types,
V1 is received and held; a second `TestServices` over the same database
receives V2, then `releaseHeldVersions`. V2 is not held, the note reads V2
before the release, and afterwards the note is V1 and the single copy's
document is V2's. The user's text is gone.

Serialisation this plan leans on: `DatabaseTransactor.run` is
`AppDatabase.transaction`, and drift runs one transaction at a time on a
connection, nesting a `run` inside another. Two operations that each run
inside `Transactor.run` cannot interleave; a read outside one can land
between the statements of another operation that is also outside one.

`NoteService` takes its `Transactor` as a constructor argument, and
`TestServices` builds the `DatabaseTransactor` it hands every service.

## Implementation Strategy

1. **`holdIfEditing` decides and holds in one `Transactor.run`.** Hold when
   a version is already held for the note (read from the table), or when
   the note is open and owes a snapshot, as today. The upsert already
   gives the replacement its shape. Every hold adds to `_heldNotes`, as
   today.
2. **`_release` takes a note id and reads the held version inside its
   transaction.** No row, nothing to do: no copy, no write, no notice.
   The order inside the transaction is unchanged. `endSession` and
   `releaseHeldVersions` pass ids.
3. **Docs say it**: the sentence in ADR-0030 §2, the editor page's table
   and release paragraph, the sync-loop paragraph, and a trap on the
   editor page (below). Doc comments on the symbols whose contract moved.

Rejected on the way:

```yaml
wait_for_launch_release_before_first_flush: >-
  maintainer, in the description: closes only the launch window and ties
  sync's scheduler to a notes startup step
endSession_reads_the_table_instead_of__heldNotes: >-
  the set is there because closing an editor asks on every screen pop; the
  gap it leaves (a launch release that failed, then no arriving version)
  is the accepted consequence the description names
revision_entry_on_ADR-0030: maintainer, in preparation — the sentence only
```

The trap, as a claim for its heading: **a hold outlives its session, so
whether a note is open does not decide whether a version applies.** Its
prose names the two windows (launch release unawaited; `endSession` after
`_openNotes.remove`) and why the read and the decision each belong inside
a transaction. `binds:` `frontend/lib/notes/domain/note_service.dart` and
`frontend/lib/notes/data/held_note_version_repository.dart`.

The ADR sentence, to add to §2 after the three branches:

> **A note already holding a version holds the next one too**, whether or
> not it is still open: decision 3 keeps one row per note, and a version
> applied beside a hold would be written over by the older one when that
> hold is released.

## Files to Modify

```yaml
frontend/lib/notes/domain/note_service.dart:
  holdIfEditing (the rule, one transaction), _release (by id, read inside),
  endSession and releaseHeldVersions (pass ids), and the doc comments of
  those four and of _heldNotes
frontend/lib/notes/data/held_note_version_repository.dart:
  doc comment of hold only ("during the same session" is no longer the
  only case); no behaviour change
frontend/lib/notes/domain/note_record_handler.dart:
  doc comment of heldInstead ("a note somebody is typing into")
frontend/lib/sync/domain/record_handler.dart:
  doc comment of heldInstead, the one sentence that says only a note
  somebody is typing into is held; nothing else in the file
frontend/test/notes/editor_session_test.dart:
  new tests in the group 'a version arriving under a live editor'
frontend/test/support/test_services.dart:
  only if a test needs a seam; an optional argument whose default is the
  wiring the app uses today
doc/adr/0030-versions-arriving-under-a-live-editor.md: the §2 sentence
frontend/doc/architecture/editor.md:
  the table under "A live session is a writer", the endSession / launch
  paragraphs (the read is inside the transaction), and the trap
doc/architecture/sync-loop.md:
  the "A note with a live editor is the exception" paragraph
frontend/doc/architecture/outbox-gate.md:
  added in execution — the clause saying what `frozen-by-owning-domain`
  is today, which criterion 6's "wherever" reaches
frontend/doc/architecture/settings-and-bootstrap.md:
  added in execution — the clause naming the one case a note is not
  overwritten, for the same reason
```

## Task Checklist

1. Baseline before the first edit: `fvm flutter analyze`, `fvm flutter
   test`, `cairn arch check`, `cairn adr check`. Record anything already
   red in the log.
2. Tests first, each named after the behaviour. What has to be proven:
   - at launch, a version arriving for a note that holds one and is not
     open is held, not applied — the note's tables still hold the local
     text — and the release then writes that version, makes exactly one
     copy holding the local text, and leaves no held row. **Fails today**
     (reproduced).
   - a version held after a release has been decided and before its
     transaction runs is the version the release writes, and no held row
     remains — at launch and in `endSession`.
   - after the replacement, the held row's `supersedes` is the first
     version's (may already pass: the upsert does it today; it guards the
     new branch).
   - a version arriving while a release commits is written by that release
     or applied after it, and never left held on a released note.
   - a note with no held version is applied when not open and held only
     while open with an unassembled edit: the existing tests in the group
     and in `sync_engine_test.dart` stay green unedited.
3. Change `holdIfEditing`.
4. Change `_release` and its two callers.
5. Doc comments (Files to Modify).
6. ADR-0030 §2, `editor.md` (table, paragraphs, trap), `sync-loop.md`.
7. `fvm dart format .`, then the Definition of done.

## Boundaries

```yaml
frontend/lib/app.dart: >-
  untouched. The launch release stays post-frame and unawaited; making the
  first flush wait on it is the rejected alternative
frontend/lib/sync/**: >-
  no code change. RecordGateway.receive keeps its flush-before-apply
  outside the transaction and SyncEngine is not taught about notes. The
  only edit is the heldInstead doc sentence in record_handler.dart
_release_inside_the_transaction: >-
  the order snapshot → withdraw → copy → write held → release stays
  exactly as it is; F083 inserts its sealing around it and its plan reads
  note_service.dart as this task leaves it
F083: >-
  no sealing, no prepared attachment list, no parameter added for it
_heldNotes: >-
  stays the shortcut endSession asks; not replaced by a table read
held_note_versions: >-
  no schema change, no migration; hold's upsert semantics (newest payload,
  first supersedes) unchanged
isHolding / isHoldingAnyVersion / NoteRecordHandler.isFrozen: unchanged
no_held_version_path: >-
  a note with no held row behaves as today in all three ADR-0030 §2
  branches, including the flush-then-apply of "no session"
ADR-0030: >-
  the one §2 sentence. No Revisions entry, no `revised`, no rationale,
  edge or binds change
```

## Definition of done

```sh
cd frontend && fvm flutter analyze             # No issues found
cd frontend && fvm flutter test                # all green
cairn arch check                               # no findings
cairn adr check                                # no findings
grep -n "_release(HeldNoteVersion" frontend/lib/notes/domain/note_service.dart
                                               # returns nothing
grep -c "holds the next one too" doc/adr/0030-versions-arriving-under-a-live-editor.md
                                               # 1
cairn context frontend/lib/notes/domain/note_service.dart | grep -i "hold outlives its session"
                                               # the trap is listed
git diff --stat -- frontend/lib/app.dart frontend/lib/sync/domain/sync_engine.dart \
  frontend/lib/sync/domain/record_gateway.dart frontend/lib/database
                                               # empty
```

By reading: every paragraph named under Files to Modify for
`editor.md` and `sync-loop.md` says a note already holding a version
holds the next one, and none still says a hold happens only under an
open editor with an unassembled edit.

## Risks

```yaml
a_test_that_cannot_reach_the_window: >-
  receiving V2 before calling the release proves the launch criterion but
  passes with _release still reading outside its transaction, once
  holdIfEditing is fixed. The second test in step 2 has to fail against
  a _release that reads before its transaction and pass against one that
  reads inside; revert the read for a moment to see it fail
atomic_hold_is_assumed_not_seen: >-
  the "never left held on a released note" claim rests on drift running
  one transaction at a time. If the test for it passes whether or not
  holdIfEditing opens a transaction, it is not isolating the window
a_no-op_release_that_announces: >-
  a release finding no row must not emit a copy notice or a remote apply;
  a stray "kept a copy" snackbar on closing a note is what would show it
a_frozen_note_absorbs_versions: >-
  a note whose release throws now holds every version that arrives and
  stays frozen until a later release; accepted in the description, not a
  defect to fix here
nesting_under_receive: >-
  holdIfEditing's transaction opens under RecordGateway.receive, which is
  not in one; if a caller ever wraps receive in a transaction the hold
  nests, which Transactor allows. A hang in the sync_engine tests is what
  would show otherwise
```
