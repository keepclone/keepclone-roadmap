# Name a note's attachments on its record, and hold it until they are stored

# Abstract

A blob the account cannot fetch must not be a reference it can pull

# Context

`F069` gives the client a blob it can seal, keep, deliver and fetch, and
nothing that references one. This is the reference: the field on the note
record, and the rule that keeps a note from being published before the bytes
it names are somewhere a sibling can get them.

**Split out of `F070` on 2026-09-10**, during `F069`'s preparation. `F070`
carried two things — a note naming its blobs, and a note drawing them — and
`F069` carried a third that belongs with the first:

```yaml
found: >-
  `F069`'s third acceptance criterion required the outbox hold, which needs
  the `attachments` field, which was `F070`'s - and `F070` depends on
  `F069`. The criterion could not be met by the task carrying it.
settled: >-
  The gate asks the domain that owns the record rather than reading a note's
  field itself (ADR-0023), so the hold belongs with the field. The field, the
  hook and the hold are one task; drawing them is another.
```

## What the design already settles

```yaml
the field: >-
  `attachments: [{hash, mime, width, height}, ...]` on the note payload,
  beside `title` and `document` - not nodes in the document
  (ADR-0034). None of it is on the wire: the whole payload is sealed under
  the record envelope, so `mime` and the dimensions are as private as the
  title is.
the dimensions: >-
  On the note rather than inside the blob, because a card's height is a
  declared function of its content (ADR-0031) and the list lays out the grid
  before fetching a byte. That is what `F070` then draws with.
the hold: >-
  `blobs-not-yet-stored`, ADR-0028's sixth reason, added by its 2026-09-10
  revision. A note naming a hash the server has not got is a note no sibling
  can render, and a blob is addressed by content hash rather than by
  anything a fetch could resolve another way - so the row waits for its
  bytes. It is the one hold that resolves without anyone deciding anything.
  Pushing the note anyway and uploading synchronously were both rejected;
  the second would make attaching something you cannot do offline.
the route: >-
  Sync asks the record's own domain which hashes it needs, through a new
  `RecordHandler` hook beside `isFrozen` (ADR-0023). Reading `attachments`
  out of the queued row's payload in the gate was rejected in `F069`'s
  preparation: it would make a note's field one that sync understands
  generically.
empty: >-
  A note whose only content is a photograph is not empty (ADR-0034). It is
  announced to the account, and closing the editor that created it does not
  discard it. `holdsContent` asks for a title or body text today, and `F006`
  discards a new note with neither.
```

## What this is not

Drawing an attachment is `F070`, which keeps that half and depends on this
one. Producing bytes is `F072`. Reclaiming a blob nothing references is
`F071`, which needs the reference set this field makes readable. Saying
something to the user about a refused attachment is `F077`.

# Goal

Let a note say which blobs it holds, and stop the account ever seeing a note
that references bytes it cannot fetch - so that `F069`'s pipeline becomes
something a note can point at, and `F071` has a reference set to subtract.

# Acceptance Criteria

- A note record carries its attachment references, and they survive a round
  trip through the wire into another device's copy - hash, mime and
  dimensions alike.
- A note referencing a blob the server has not got is held in the outbox
  under a typed reason of its own, and is released once the blob is stored,
  without anything else having to notice.
- That hold is not reported as a fault: attaching an image does not turn the
  sync surface amber or put the note on a screen of things needing
  attention, while the edit still counts as undelivered.
- The gate learns which blobs a record needs by asking the domain that owns
  it, not by reading a note's field itself; a kind with nothing to say
  answers nothing without knowing the question was about attachments.
- A note whose only content is an attachment is not treated as empty: it is
  announced to the account, and closing its editor does not discard it.
- Removing an attachment from a note removes the reference and leaves the
  blob alone.
- A record written by a build that does not know this field is still read,
  per whatever ADR-0026 rung the open question below settles on.
- ADR-0028's 2026-09-10 revision stops naming `F069` as where the sixth hold
  reason lands, and ADR-0034's closing paragraph stops naming `F070` as
  where the field lands. Both name this task, and ADR-0034's sentence about
  the ADR-0026 question moves with it.
- `doc/architecture/records.md` describes the field, and
  `frontend/doc/architecture/outbox-gate.md` describes the sixth reason.

# Open Questions

- **Whether this is a payload format generation.** ADR-0026 has readers
  degrade deliberately across four rungs. A note gaining an optional field
  may be additive - an older reader ignores it and loses only the images -
  or it may be a generation, because an older reader that round-trips a note
  would silently drop attachments a newer device attached. The second
  reading looks right and it is not settled. Inherited whole from `F070`.

# Evidence

- `doc/adr/0034-attachments-are-a-list-on-the-note-record.md` - the field,
  and why the dimensions are on the note
- `doc/adr/0028-outbox-gate.md` - the gate, and the 2026-09-10 revision
  adding the sixth reason and naming the wrong task for it
- `doc/adr/0023-records-route-to-their-domain.md` - why the gate asks the
  domain
- `doc/adr/0026-payload-format-versioning.md` - the reader ladder the open
  question is about
- `frontend/lib/sync/domain/record_handler.dart` - `isFrozen`, the hook this
  one sits beside
- `frontend/lib/sync/domain/sync_engine.dart` - `_gate`, `_passGate`,
  `_holdFor`
- `frontend/lib/sync/domain/sync_status.dart` - `_needingAttention`, which
  is what keeps a hold from reading as a fault
- `frontend/lib/notes/domain/note_content.dart` - `holdsContent`
- `F069` - the preparation session this was split out of, and the pipeline
  this references
