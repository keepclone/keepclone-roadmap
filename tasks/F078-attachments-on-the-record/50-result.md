# Result

## Commit

```text
feat(notes): let a note name the blobs it holds, and wait for them

A note record carries an `attachments` list beside its title and body:
the blob's address, what its bytes are, and — for a picture — the size
the list reserves before fetching anything. Locally it is a relation in
the note's own order, because that order is the user's.

The outbox will not let a note out ahead of its bytes. A record naming
a blob the server has not confirmed is held under a sixth typed reason,
which clears on the next flush that finishes the upload and is reported
to nobody: attaching a photograph is not something gone wrong. Which
hashes a record names is asked of the domain that owns it, so a note's
field stays the notes domain's rather than becoming something sync
understands generically.

A malformed entry holds the record instead of being dropped from it.
A dropped reference is one the orphan sweep would then collect, which
costs an account a live attachment; a held record costs a round trip.

Closes F078
```

## Summary

`F069` left a pipeline that can seal, keep, deliver and fetch a blob, with
nothing referencing one. This is the reference and the rule that goes with
it. Two places are worth a reviewer's attention:

```yaml
the precedence in `_holdFor`: >-
  `blobs-not-yet-stored` is last, after the fork check. Everything above it
  is something this device cannot resolve on its own; this one resolves
  itself. A record that is both forked and waiting on bytes reports the
  fork, because that is the one somebody has to act on.
the two hand-built snapshots: >-
  `NoteService._writeConflictCopy` and `_chosen` assemble a `NoteSnapshot`
  field by field, and the new field has a default — so both compile without
  it and silently lose every image on a fork. Both carry it, and both have
  a test.
```

## Changes

```yaml
new:
  frontend/lib/notes/domain/note_attachment.dart: >-
    The entry and its codec. `hash` is a blob address, `mime` is non-empty,
    and `width`/`height` are required for an `image/*` entry and optional
    otherwise. Anything else throws `FormatException`, which the reader
    turns into a quarantined record.
  frontend/lib/notes/data/note_attachments_table.dart: >-
    `(noteId, position, ciphertextHash, mime, width?, height?)`, keyed on
    `(noteId, position)` and indexed by hash for the sweep that will read
    it. `position` is dense from zero.

modified — the record:
  frontend/lib/notes/domain/note_snapshot.dart: >-
    `attachments`, defaulting to const [], emitted only when non-empty.
  frontend/lib/notes/domain/note_record_handler.dart: >-
    `attachments` declared in `payloadFields`, and `blobsIn` reading the
    hashes out defensively - an entry the reader would refuse contributes
    nothing here rather than raising inside the gate's pass.
  frontend/lib/notes/data/note_repository.dart: >-
    Reads the relation in `snapshot`, writes it in `replace`, drops it in
    `forget`, and owns `attachmentsOf`, `attachmentCount`, `addAttachment`
    and `removeAttachment`. A detach renumbers the survivors.
  frontend/lib/notes/domain/note_service.dart: >-
    `attach` and `detach`, both inside the transactor and both touching
    the note; the field carried through `_writeConflictCopy` and `_chosen`;
    `_discardIfEmpty` reading the count from the database.
  frontend/lib/notes/domain/note_content.dart: >-
    `holdsContent` asks a third question. Its doc no longer claims an empty
    note is never announced to the account, which was never true.
  frontend/lib/database/app_database.dart: the table. `schemaVersion` is
    still 1.

modified — the gate:
  frontend/lib/sync/domain/record_attention.dart: >-
    Two doc comments that named one non-fault hold and now name two.
    `isFrozen` and `canRetry` are unchanged: re-assembling the record
    changes nothing about a byte count, and the record is writable.
  frontend/lib/sync/domain/record_handler.dart: >-
    `blobsIn`, a pure virtual defaulting to the empty set.
  frontend/lib/sync/domain/record_gateway.dart: the decoding and routing half.
  frontend/lib/sync/domain/outbox_hold.dart: >-
    `blobsNotYetStored`, with what clears it and why it is not a fault.
  frontend/lib/sync/domain/sync_engine.dart: >-
    `PendingBlobUploads`, a required callback beside `DeliverPendingBlobs`;
    `_gate` reads the set once per pass and decodes nothing when it is
    empty; `_holdFor` gains its last branch; `_blobsNamedBy` keeps an
    undecodable row from stopping the flush for the records that are fine.
  frontend/lib/sync/sync_module.dart: the wiring, from the blob store.
  frontend/lib/sync/domain/sync_status.dart: >-
    `_needingAttention` filters the new value beside `frozenByOwningDomain`.
  frontend/lib/sync/presentation/record_attention_text.dart: the sentence.

modified — one definition of an address:
  frontend/lib/sync/domain/blob_envelope.dart: `isBlobAddress`.
  frontend/lib/sync/data/file_blob_bytes.dart: >-
    Its private regular expression replaced by that call. What it refuses
    is unchanged, and its existing tests pass untouched.
```

## Tests

```yaml
fvm dart format .:    nothing left to reformat
fvm flutter analyze:  No issues found
fvm flutter test:     All tests passed - 2091, from a baseline of 2045
cairn arch check:     no findings
```

Forty-six new tests, in three files:

```yaml
test/notes/note_attachment_test.dart: >-
  The round trip, a non-image entry emitting no dimensions, and each
  refusal named in the acceptance criteria - no hash, an address that is
  not 64 lowercase hex, no mime, an image missing either dimension, a
  fractional pixel - plus a refused entry refusing the list it was in.
test/notes/note_attachments_test.dart: >-
  Attach, detach, ordering, the same blob twice, a detach leaving the
  bytes alone, the round trip through a sibling's copy, an absent key
  reading as none, forgetting a note taking its references, a conflict
  copy keeping the attachments of the version it was made from, a copy
  resolved back over its original carrying them over, and the four
  discard cases.
test/sync/outbox_blob_hold_test.dart: >-
  The four claims the gate is for - held while pending, released once the
  blob is confirmed with nothing releasing it, only the record that names
  it, and the shell's status unchanged while the pending count is not -
  plus a record that is also forked reporting the fork, a kind with
  nothing to say answering nothing, a malformed entry contributing no
  hash, a payload nothing can decode not stopping the flush, and the
  pending-set-empty short circuit decoding nothing at all.
```

**The baseline was taken before the first edit**, and the checkout's
generated output had to be regenerated first: `lib/_gen/` is gitignored and
predated `F069`'s blobs table, so `flutter analyze` opened with 18 errors
that had nothing to do with this branch. `build_runner` cleared all 18.

**Not run, and why**: `backend/./gradlew test` (no Kotlin changes);
`backend/tool/smoke_test.py` and `frontend/test_live/` (both need the shared
stack, and no wire endpoint changed); `frontend/tool/golden_path_check.py`.

**The golden path was deliberately not extended.** It reads `notes`,
`documents`, `labels`, `note_labels` and four sync tables by name, so a new
table it does not read leaves it correct — and there is nothing on a device
to check: no screen attaches anything and nothing draws one. It is a check
of the golden path, and attaching a photograph is not on it yet.

## Documentation

```yaml
updated:
  doc/adr/0028-outbox-gate.md: >-
    `built: full`, `built_note` gone, and a 2026-09-11 revision saying the
    sixth reason exists, where it sits in the precedence and why it is
    filtered out of what the shell reports.
  doc/adr/0034-attachments-are-a-list-on-the-note-record.md: >-
    `built: partial` with a note saying which half. The example shape shows
    a second entry without dimensions, and the paragraph under it says the
    dimensions are the image case. The closing section names this task and
    answers the ADR-0026 question rather than deferring it - the clause
    claiming a round-tripping reader would drop the field is corrected,
    because ADR-0026 §3's round-trip rule carries it.
  doc/architecture/records.md: >-
    The Attachments section: what an entry carries, what is refused and
    why refusing beats dropping, the same generation answer, and what is
    built.
  frontend/doc/architecture/outbox-gate.md: >-
    A sixth bullet, the two holds that are not faults as one paragraph
    rather than one, and why the pending set is read before anything is
    decoded.
  frontend/doc/architecture/attachments.md: >-
    What now points at a blob, and a "what is not here" that is honest
    about which end is missing.
  frontend/doc/architecture/persistence.md: >-
    The row, and why it carries a `position` where `note_labels` does not.
  frontend/doc/slices/notes/notes.md: >-
    What the slice now owns, and that a photograph is content.

left alone, deliberately:
  doc/adr/0014-attachments-as-content-addressed-blobs.md: >-
    Still `built: none`. Its own 2026-09-10 revision says the collection
    task is what turns it into a description of what was built.
  ADR-0028 decision 3's classification: >-
    It files a storage quota under "temporary", which is wrong for a full
    account. Named in that decision's revision as F077's.
  frontend/tool/golden_path_check.py: see above.
```

## Follow-up

```yaml
nothing in `lib/` calls `attach` or `detach`: >-
  By design, the way F069 ended at `returnToPending`. The picker that
  produces bytes is F072 and the grid that draws them is F070.
a note may name a blob this device does not hold: >-
  It arrived from the account, and `BlobService.open` downloads it. There
  is no surface that says "fetching" yet, which is F070's to decide.
the hold is invisible while it stands: >-
  Correct today - it is not a fault, and it clears itself. If it ever
  stops clearing, nothing on screen would say so. F077 owns what is said
  about an attachment the server refuses, which is the case where it
  genuinely stops clearing.
