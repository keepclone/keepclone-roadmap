# Log

## Baseline, before the first edit

The checkout's generated output (`frontend/lib/_gen/`, gitignored) predated
`F069`'s blobs table, so `flutter analyze` opened with 18 errors in
`blob_repository.dart` against a `BlobsCompanion` that had never been
generated here. `fvm dart run build_runner build` cleared all 18. Not part
of the change and not in any diff.

```yaml
fvm dart format .:      Formatted 329 files (0 changed)
fvm flutter analyze:    No issues found  (after build_runner; see above)
fvm flutter test:       All tests passed! - 2045 tests
cairn arch check:       no findings

greps for what this change introduces - all empty, as predicted:
  blobsNotYetStored:                exit 1
  blobsIn:                          exit 1
  'attachments' under lib/sync/:    exit 1
  isBlobAddress:                    exit 1 (note_attachment.dart absent)
  attachments in note_snapshot /
    note_record_handler:            exit 1
  NoteAttachment in presentation:   exit 1
  noteAttachments join:             exit 1
  F078 in the three records:        exit 1

greps for what this change removes - one-sided, as predicted:
  0-9a-f]{64} outside blob_envelope: file_blob_bytes.dart:23
  F070 in ADR-0034 / records.md:     0034:168, records.md:121
  built_note in ADR-0028:            0028:8

nothing bumped, and it stays that way:
  payloadGeneration = 1   payload_format.dart:16
  schemaVersion => 1      app_database.dart:67
```

No line contradicted its own expectation.

## What the plan did not say, and had to be decided

```yaml
the gate needed a second callback, not a dependency: >-
  The plan says `_gate` reads `BlobStore.pendingUploads()`, and the engine
  holds no `BlobStore` - `DeliverPendingBlobs` is a callback, with a doc
  comment saying why: the engine drives the order of a flush and owns none
  of what runs in it. So `PendingBlobUploads` was added beside it, required
  for the same reason its neighbour is. A composition answering "nothing is
  pending" would release every record the moment it was queued, which is
  the exact bug the hold exists to stop, and it would look like everything
  working. That cost eight test construction sites one line each.

detach is keyed on a hash, so the list is unique by one: >-
  `detach(noteId, hash)` has no way to say which of two entries naming one
  blob it meant, so `addAttachment` ignores a hash the note already holds
  and says so, the way `linkLabel` does. The alternative - allowing the
  same picture twice and keying detach on position - is a different
  operation than the plan named.

`forget` had to drop the rows too: >-
  Not in the checklist, and the same treatment `note_labels` already gets
  three lines above. A reference row outliving its note goes on naming a
  blob on behalf of a note nobody holds, and the orphan sweep subtracts
  what is referenced - so those bytes would never be reclaimed.

the gate's decode, not only the hook, had to be total: >-
  The plan's risk names the hook. `RecordGateway.blobsIn` decodes before it
  routes, and `RecordPayload.decode` throws `UnreadableRecord` on a payload
  that is not JSON or names no kind - outside the hook and inside the same
  pass. `SyncEngine._blobsNamedBy` catches it: a row that cannot be read
  names no blobs and goes to the server, which either stores it or refuses
  it by name. One unreadable row must not stop the flush for the records
  that are fine.
```

## The plan's gate against its own Files to Modify

`Files to Modify` asks ADR-0034's `built_note` to say "nothing draws one
yet (F070)", and **Definition of done** greps ADR-0034 and
`records.md` for `F070` expecting nothing. Read as an instruction to write
that id, the two cannot both hold.

Taken as the plan citing the task for its own reader rather than dictating
the string: both hold, and that is the reading this took. The acceptance
criterion is that the `built` field "names what is built and what still is
not", which it does without an id - and the grep exists to prove the stale
"the field lands with `F070`" pointer is gone, which naming a different
task in a fresh sentence would defeat for no gain. `F078` is named in all
three records, as the same gate requires.

## Not a defect, but worth the next reader's time

`note_content.dart`'s doc claimed an empty note "is never announced to the
account". It never was: `createNote` marks it dirty immediately, and the
discard on close is what takes it back. Corrected in the same pass rather
than extended with a third clause that would also have been wrong. The
plan predicted this one.
