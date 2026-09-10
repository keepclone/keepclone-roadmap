# Plan

## Analysis

### What exists

```yaml
the pipeline (F069, done):
  frontend/lib/sync/domain/blob_service.dart: >-
    `attach(plaintext) -> ciphertextHash`, `open(hash)`, `uploadPending()`.
    Nothing in `lib/` calls `attach`; it is what this task gives a caller.
  frontend/lib/sync/domain/blob_store.dart: >-
    `pendingUploads()` is every blob the server has not confirmed, oldest
    first. That set is the whole of "not yet stored" - a referenced hash
    with no row here is one this device never sealed, so it arrived from
    the account and the server has it.
  frontend/lib/sync/domain/sync_engine.dart:154: >-
    `_flush` runs `_deliverPendingBlobs()` before `_pushQueued`, so in an
    online pass the upload finishes and the note goes out in the same
    flush. The hold is what an offline or failed upload leaves behind.

the gate (F043, done):
  frontend/lib/sync/domain/sync_engine.dart:837: >-
    `_gate` reads the whole outbox, groups by record, and `_holdFor`
    answers with one `OutboxHold` or null. Precedence is "how little this
    device can do about it": quarantine, owning domain, newer writer,
    fork.
  frontend/lib/sync/domain/outbox_hold.dart: five values, no sixth.
  frontend/lib/sync/domain/sync_status.dart:310: >-
    `_needingAttention` filters `frozenByOwningDomain` out of everything
    the shell derives - amber, severity, remedy, the records screen -
    while the row stays inside `pendingChanges`. That is the mechanism
    the third acceptance criterion needs, already built.
  frontend/lib/sync/presentation/record_attention_text.dart:44: >-
    `reasonForRow` is an exhaustive switch over the enum. A sixth value
    does not compile without a sentence, which is why one is in scope
    here even though F077 owns what is said about a refused attachment.

the round-trip rule (F042, done):
  frontend/lib/sync/domain/record_handler.dart: >-
    `payloadFields` is the declaration; `RecordGateway.unknownFieldsIn`
    subtracts it and `snapshot_queue.dart:189` carries the remainder
    through an edit. This is why the field is additive: it exists, and
    ADR-0034's worry predates it.

the note record:
  frontend/lib/notes/domain/note_snapshot.dart: >-
    `toJson`/`fromJson`, with `ForkOrigin` as the precedent for a nested
    value: a plain class, `fromJson(Object?)`, throwing `FormatException`
    on a shape it was not promised.
  frontend/lib/notes/data/note_repository.dart:132: >-
    `snapshot()` reads the row and joins `note_labels`; `replace()` writes
    the row and `_replaceLabels`. Both are where an attachments read and
    write go.
  frontend/lib/notes/domain/note_service.dart:670,818: >-
    `_writeConflictCopy` and `_chosen` build a `NoteSnapshot` field by
    field. A field added to the class and not to these two is silently
    dropped on every conflict - the compiler does not help, because both
    fields are optional.
  frontend/lib/notes/domain/note_content.dart: >-
    `holdsContent(title:, document:)`, one caller:
    `NoteService._discardIfEmpty`.
```

### What is not there

`grep -rn "attachments" frontend/lib/` returns nothing outside
`frontend/doc/`. No table, no field, no hook, no hold.

### The two facts the shape rests on

```text
outbox contentJson is plaintext   `_resolveFork` already decodes it and
                                  hands the domain a Map. Encryption is at
                                  push time, so the gate may read a payload.

a hash with no local blob row     came from the account, so the server has
                                  it. Only `pendingUploads()` is missing.
```

## Implementation Strategy

Four seams, in dependency order. Nothing here draws anything and nothing
reaches a picker: this task ends at a domain operation with no caller in
`lib/`, the way `F069` ended at `returnToPending`.

### 1. The entry, and one definition of an address

`NoteAttachment` in `notes/domain/note_attachment.dart`, modelled on
`ForkOrigin`: a plain immutable class with `toJson`, a static
`fromJson(Object?)`, `==` and `hashCode`.

```yaml
hash:   required, 64 lowercase hex
mime:   required, non-empty
width:  int?, required when `mime` starts with `image/`
height: int?, same
```

Anything else throws `FormatException`, which `RecordHandler.readPayload`
turns into `UnreadableRecord` and the record is quarantined. **Refused
rather than dropped**, because a dropped entry is a reference that vanishes
and `F071` deletes what nothing references.

"64 lowercase hex" already exists as `FileBlobBytes._address`, in
`sync/data/`, which the notes slice may not reach. Lift it to
`sync/domain/blob_envelope.dart` - where `sha256Hex` and the address
already live - as `bool isBlobAddress(String)`, and have both callers use
it. Copying the regular expression into the notes slice was rejected: two
definitions of one wire shape drift, and the shape is a cross-client
contract.

### 2. The field, and the row under it

`NoteSnapshot` gains `List<NoteAttachment> attachments`, defaulting to
`const []`, emitted only when non-empty - an absent key is a note with
none, which is what makes a payload written before the field an ordinary
note rather than an older one.

Locally it is `note_attachments`, a relation table beside `note_labels`:
`(noteId, position, ciphertextHash, mime, width?, height?)`, primary key
`(noteId, position)`. `position` is the note's own order, which is what a
grid draws in; `note_labels` sorts by id for byte-stability, and this one
must not, because the order is the user's.

**It does not go on `Note`.** `Note` is what the list query emits through
`_withLabels`/`_groupRows`, and a second left join there multiplies rows
per note. What needs the attachments in this task is the snapshot
assembly and the discard rule, and both read them directly. How the list
and the editor read them is `F070`'s, along with what it costs.

`AppDatabase.schemaVersion` stays 1: there is no install history to
migrate, which is what its own comment says the number is waiting for.

### 3. The hook, and the sixth hold

```dart
// record_handler.dart, beside isFrozen
Set<String> blobsIn(Map<String, Object?> json) => const {};
```

A pure function with a default of nothing, so labels, settings and devices
answer without knowing the question was about attachments.
`NoteRecordHandler` overrides it and reads the hashes out of
`json['attachments']` **defensively**: the gate must not throw on a payload
the reader would quarantine, so an entry that is not a map or carries no
string hash contributes nothing here rather than raising.

`RecordGateway.blobsIn(String contentJson)` decodes and routes, the way
`resolveFork` does.

In `_gate`, read `BlobStore.pendingUploads()` once per pass, beside
`heldRecordIds()` and `minWriteOf`. **When it is empty, nothing is decoded
at all** - that is the common case, and a note payload is capped at 1 MiB,
so decoding every queued row on every five-second tick is a cost worth not
paying.

`_holdFor` gains a branch returning `OutboxHold.blobsNotYetStored`. Its
place in the precedence is **last, after the fork check**: every reason
above it is something this device cannot resolve on its own, and this one
resolves by itself on the next flush. A record that is both forked and
waiting on bytes reports the fork, because that is the one somebody has to
act on.

The hold is recomputed every pass like the other four, so it clears when
the upload confirms - nothing remembers it and nothing releases it
explicitly.

### 4. What the shell says

`_needingAttention` filters the new value out beside
`frozenByOwningDomain`: nothing has gone wrong, and the row stays inside
`pendingChanges` as an edit that is waiting. `reasonForRow` gains its
branch, which the editor renders through `attentionFor` - the one surface
that reads the whole of `held`. `RecordAttention.canRetry` and `isFrozen`
are left alone: re-assembling changes nothing about a byte count, and the
record is perfectly writable.

### 5. Content, and the two operations

`holdsContent` gains a third input - a bool rather than the list, since it
asks one question - and `_discardIfEmpty` reads it from the repository.
Its doc comment says an empty note "is never announced to the account",
which was never true (`createNote` marks it dirty immediately); the
sentence is corrected in the same pass rather than being extended with a
third clause that is also wrong.

`NoteService` gains `attach(noteId, NoteAttachment)` and
`detach(noteId, hash)`. Both write the table inside the transactor and
`markDirty` the note. **Neither touches `BlobService`**: detaching removes
a reference and nothing else, and reclaiming the bytes is `F071`.

## Files to Modify

```yaml
new:
  frontend/lib/notes/domain/note_attachment.dart: >-
    The entry and its codec. The one place the wire shape of an attachment
    reference is written down on the client.
  frontend/lib/notes/data/note_attachments_table.dart: >-
    The seventeenth table, in the slice that owns it.
  frontend/test/notes/note_attachment_test.dart: the codec and its refusals.
  frontend/test/notes/note_attachments_test.dart: >-
    Attach, detach, the round trip through `snapshot`/`replace`, the
    conflict paths, and the discard rule.
  frontend/test/sync/outbox_blob_hold_test.dart: >-
    The gate: held while pending, released once confirmed, not a fault,
    and a kind that answers nothing.

modified — sync:
  frontend/lib/sync/domain/blob_envelope.dart: `isBlobAddress`.
  frontend/lib/sync/data/file_blob_bytes.dart: >-
    Its private regular expression replaced by that call. What it refuses
    does not change.
  frontend/lib/sync/domain/outbox_hold.dart: >-
    `blobsNotYetStored`, with what clears it and why it is not a fault.
  frontend/lib/sync/domain/record_handler.dart: `blobsIn`, defaulting to none.
  frontend/lib/sync/domain/record_gateway.dart: the routing half of it.
  frontend/lib/sync/domain/sync_engine.dart: >-
    `_gate` reads the pending set; `_holdFor` gains its last branch.
  frontend/lib/sync/domain/sync_status.dart: >-
    `_needingAttention` filters the new value.
  frontend/lib/sync/presentation/record_attention_text.dart: the sentence.

modified — notes:
  frontend/lib/notes/domain/note_snapshot.dart: the field, both directions.
  frontend/lib/notes/domain/note_record_handler.dart: >-
    `payloadFields` gains `attachments`; `blobsIn` overridden.
  frontend/lib/notes/domain/note_content.dart: >-
    The third input, and the sentence that was wrong.
  frontend/lib/notes/domain/note_service.dart: >-
    `attach`, `detach`, `_discardIfEmpty`, and the two hand-built
    snapshots - `_writeConflictCopy` and `_chosen`.
  frontend/lib/notes/data/note_repository.dart: >-
    Reading the table in `snapshot`, writing it in `replace`, the count
    the discard rule asks for, and the two operations' rows.
  frontend/lib/database/app_database.dart: the table.

modified — docs and decisions:
  doc/adr/0034-attachments-are-a-list-on-the-note-record.md: >-
    `built: partial`, with `built_note` saying the field and its rules
    exist and nothing draws one yet (F070). The closing paragraph names
    this task and answers the ADR-0026 question; the clause claiming an
    older reader would drop the field is corrected, since the round-trip
    rule carries it. The example shape says the dimensions belong to an
    image entry rather than to every entry - a narrowing of what is shown,
    not of r5's argument, which is about a card's height.
  doc/adr/0028-outbox-gate.md: >-
    `built: full`, `built_note` gone, and a revision line saying the sixth
    reason exists.
  doc/architecture/records.md: >-
    The Attachments section: the entry's fields, what is refused, and the
    same generation answer as the ADR.
  frontend/doc/architecture/outbox-gate.md: >-
    A sixth bullet, and the second half of the "not a fault" paragraph.
  frontend/doc/architecture/attachments.md: >-
    What now references a blob, and what still does not.
  frontend/doc/architecture/persistence.md: the row.
  frontend/doc/slices/notes/notes.md: what the slice now owns.
```

## Task Checklist

1. Establish the baseline: run every mechanical line in **Definition of
   done** before the first edit and record what each answers now.
2. `isBlobAddress` in `blob_envelope.dart`; `FileBlobBytes` uses it. Its
   existing tests still pass unchanged.
3. `NoteAttachment` with its codec, and its tests: a round trip, and each
   refusal named in the acceptance criteria.
4. The table, `AppDatabase`, and `build_runner`.
5. `NoteSnapshot.attachments`, both directions, with an absent key reading
   as none and an empty list emitting no key.
6. `NoteRepository`: read in `snapshot` ordered by `position`, write in
   `replace`, plus the count and the two row operations.
7. `NoteService.attach`/`detach`, and the two hand-built snapshots. Prove
   a conflict copy keeps its attachments and a resolved copy carries them
   over - both are silent losses if missed.
8. `holdsContent` and `_discardIfEmpty`; the corrected sentence.
9. `payloadFields` and `NoteRecordHandler.blobsIn`, including a payload
   whose entries are malformed contributing no hash rather than throwing.
10. `RecordHandler.blobsIn` and the gateway's routing half; a kind that
    does not override it answers nothing.
11. `OutboxHold.blobsNotYetStored`, the gate branch, and the pending-set
    read that is skipped when nothing is pending.
12. `_needingAttention` and `reasonForRow`.
13. Prove the four claims the gate is for: a note naming a pending blob
    does not leave; it leaves once the blob is confirmed; the status the
    shell derives is unchanged by it while the pending count is not; and a
    record whose branch is also forked reports the fork.
14. The decisions and the docs, in the same pass as the code.
15. Run the gate; report failures with their output.

## Boundaries

```yaml
do not put attachments on `Note`: >-
  `NoteRepository._withLabels` and `_groupRows` stay exactly as they are.
  A second left join multiplies rows per note, and the notes list's height
  memo is keyed on `Note`'s value equality (ADR-0031). How the list and
  the editor read attachments is F070's, with F070's tests behind it.

do not draw anything: >-
  No widget changes. `note_card.dart`, `note_editor_screen.dart`,
  `NotePreview` and `document_preview.dart` are F070's. The only
  presentation file touched is `record_attention_text.dart`, and only
  because its switch is exhaustive.

do not touch the blob pipeline's behaviour: >-
  `BlobService.attach`, `open`, `uploadPending`, `BlobStore` and
  `BlobEnvelope` keep their current semantics. The only edit under
  `sync/data/` is `FileBlobBytes` swapping its private regular expression
  for the shared predicate, and what it refuses must not change.

do not reclaim bytes: >-
  `detach` removes a reference. It must not call `BlobStore`,
  `BlobBytes.remove` or `returnToPending`. Collection is F071, and it is
  four rails rather than a delete.

do not bump anything: >-
  `payloadGeneration` stays 1, `NoteRecordHandler.supportedGeneration`
  stays 1, `PayloadFormat.current` is untouched, and
  `AppDatabase.schemaVersion` stays 1. This was settled in preparation on
  the `rank` precedent; a bump is forever (ADR-0026).

do not widen the reason set beyond one: >-
  ADR-0028 decision 1 says the catch never widens beyond its list. One
  value is added because that decision's own revision added it. Nothing
  else about the enum, `canRetry`, `isFrozen` or the severity mapping
  changes.

do not correct ADR-0014's `built`: >-
  It stays `none`. Its own 2026-09-10 revision says F071 is what turns it
  into a description of what was built, and the sweep is not here.

do not touch F077's territory: >-
  ADR-0028 decision 3 files a storage quota under "temporary", which is
  wrong for a full account. It is named in that decision's revision as
  F077's. Leave the classifier alone.

do not extend the golden path: >-
  `frontend/tool/golden_path_check.py` reads `notes`, `documents`,
  `labels`, `note_labels` and four sync tables by name. A new table it
  does not read leaves it correct, and there is no on-device behaviour
  here to check - nothing is drawn and nothing is attachable from a
  screen. Say so in the result rather than adding an assertion for a
  feature the device cannot exercise yet.
```

## Definition of done

Run each line before the first edit as well as after; every grep below is
about something this change introduces, so its baseline is empty or
one-sided by construction. All of them run **from the repository root**,
which is why their paths carry `frontend/`.

```sh
cd frontend && fvm dart format .                  # nothing left to reformat
cd frontend && fvm flutter analyze                # No issues found
cd frontend && fvm flutter test                   # all green, count grows
cairn arch check                                  # no findings

# the sixth reason exists and reaches all four of its readers
grep -rn "blobsNotYetStored" frontend/lib/sync/domain/outbox_hold.dart \
  frontend/lib/sync/domain/sync_engine.dart \
  frontend/lib/sync/domain/sync_status.dart \
  frontend/lib/sync/presentation/record_attention_text.dart

# the hook is routed, not read in the gate
grep -rn "blobsIn" frontend/lib/sync/domain/record_handler.dart \
  frontend/lib/sync/domain/record_gateway.dart \
  frontend/lib/notes/domain/note_record_handler.dart
grep -rn "'attachments'" frontend/lib/sync/            # returns nothing

# one definition of a blob address
grep -rn "isBlobAddress" frontend/lib/sync/domain/blob_envelope.dart \
  frontend/lib/sync/data/file_blob_bytes.dart \
  frontend/lib/notes/domain/note_attachment.dart
grep -rn "0-9a-f]{64}" frontend/lib/ | grep -v blob_envelope.dart
                                                       # returns nothing

# the field is on the record and in the declaration
grep -rn "attachments" frontend/lib/notes/domain/note_snapshot.dart \
  frontend/lib/notes/domain/note_record_handler.dart

# it did not reach the list query or a widget
grep -rn "NoteAttachment" frontend/lib/notes/presentation/  # nothing
grep -rn "noteAttachments" frontend/lib/notes/data/note_repository.dart \
  | grep -i "join"                                          # nothing

# nothing was bumped
grep -n "payloadGeneration = 1" frontend/lib/sync/domain/payload_format.dart
grep -n "schemaVersion => 1" frontend/lib/database/app_database.dart

# the records this change owes
grep -n "F078" doc/adr/0034-attachments-are-a-list-on-the-note-record.md \
  doc/adr/0028-outbox-gate.md doc/architecture/records.md
grep -n "F070" doc/adr/0034-attachments-are-a-list-on-the-note-record.md \
  doc/architecture/records.md                               # nothing
grep -n "built_note" doc/adr/0028-outbox-gate.md            # nothing
```

Out of the gate, and why: `backend/./gradlew test` (no Kotlin changes),
`backend/tool/smoke_test.py` and `frontend/test_live/` (both need the
shared stack, and no wire endpoint changes here),
`frontend/tool/golden_path_check.py` (no screen and no column it reads).

## Risks

```yaml
a conflict path drops the field silently: >-
  `NoteSnapshot`'s constructor takes `attachments` with a default, so
  `_writeConflictCopy` and `_chosen` compile without it and lose every
  image on a fork. Nothing fails; the copy is simply short. The claim to
  prove is that both carry it, and it is why they are their own checklist
  step.

the gate decodes a megabyte every five seconds: >-
  A note payload is capped at 1 MiB and `_gate` runs on every tick. The
  pending-set-empty short circuit is what keeps this at zero cost in the
  common case; a version that decodes first and asks afterwards would
  pass every test and cost a phone its battery.

the hook throws where the reader would quarantine: >-
  `blobsIn` runs on the outbox's own rows, so a payload this device wrote
  is well-formed - but a row can also be one that came back through the
  quarantine's replay. A hook that raises inside `_gate` aborts the flush
  for every record. It must be total.

a hold that never clears: >-
  If the referenced-hash set and the pending set disagree in case or in
  encoding, the note is held forever and the surface says nothing,
  because the hold is filtered out of everything the shell reports. Both
  sides are `sha256Hex`'s lowercase hex; the claim to prove is that a
  confirmed upload releases the row on the next pass.

the discard rule reads a stale count: >-
  `_discardIfEmpty` runs after the last write has committed and reads
  from the database for exactly that reason. An attachment count taken
  from anywhere else would reintroduce the bug that comment describes.
