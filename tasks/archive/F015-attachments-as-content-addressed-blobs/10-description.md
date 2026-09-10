# Attachments as content-addressed blobs

# Abstract

Keep exports images, drawings and audio

# Context

ADR-0014 designs attachments as content-addressed encrypted blobs referenced
from note content rather than inlined, and nothing is built.

**Moved to v2 on 2026-08-25**, out of v3. It is not import work - the
importer merely consumes it - and it was the only backend task in a
frontend milestone, its largest, and its hardest. It belongs where the note
model catches up with Keep's: v2 already carries the checkboxes (`F008`),
the sink and the nesting (`F010`), Keep's own markup (`F062`) and what a
card draws (`F057`). An attachment is the last thing a Keep note holds that
this app's does not.

**The `U004` dependency went in the same edit**, on `F014`'s precedent:
the import ADR decides what a lossless Keep *import* means, not whether a
note can hold an attachment - `ADR-0014` decided that. How a Takeout
attachment file becomes a blob is a mapping row, and it belongs to `U004`
and `F020` on the far side of this task rather than ahead of it.

The alternative was leaving it after v3, and it was rejected on a concrete
cost: **`F020` is idempotent by a stable derived key**, so anyone who
imported before attachments existed could never get their drawings - a
re-run skips the notes it already wrote. Building a backfill is real work
that shipping this first makes unnecessary, and it keeps v3's "no user
information lost" claim honest rather than weakened to "nothing lost
silently".

# Goal

Import needs the whole path: client-side encryption, upload and download
endpoints keyed by content hash, local cache, reference counting for purge,
and rendering in the editor. Largest item in the milestone and the one that
decides whether an import is lossless - a note whose drawing did not come
across has lost user data.

# Acceptance Criteria

- Blobs are content-addressed and encrypted client-side, with upload and
  download endpoints keyed by content hash.
- A local cache exists, and reference counting drives purge.
- Attachments render in the editor.
- ADR-0014 is revised from a design into a description of what was built.

# Evidence

- ADR-0014

# Settled in preparation

A preparation session on **2026-09-10** put every open question to the
maintainer and got an answer. **The outcome is that this task is split**,
not readied: as written it is five subsystems across both sides of the
wire, and the maintainer widened it further to every attachment kind Keep
has. What follows is what the split inherits, so no child re-derives it.

## The decisions

```yaml
reference:
  shape: >-
    An `attachments: [...]` list on the note payload, beside `title` and
    `document` - not inline AppFlowy nodes.
  why: >-
    Keep renders attachments as a grid above the title, never interleaved
    with body text. It also leaves AppFlowy untouched, keeps `holdsContent`
    and `NotePreview` meaning what they mean, and makes "which hashes does
    this note reference" one field read rather than a document walk - which
    orphan collection depends on.

ordering:
  shape: >-
    The note's outbox row is held until its blobs are stored server-side,
    under a new typed hold reason (ADR-0028).
  why: >-
    No sibling ever pulls a note referencing a hash that 404s. Attaching
    stays offline-capable, which uploading synchronously would not be.
    F046's held-records screen already reports holds.

storage:
  shape: "`bytea` in Postgres, per-blob size cap."
  why: >-
    The self-hosted stack stays one container plus Postgres and the blob is
    transactional with its row. Accepted costs: the blob passes through JVM
    heap both ways, and it grows `pg_dump`. ADR-0014 allows either.

accounting:
  server_can:
    - "per account: sum over snapshot content plus blob bytes - blind, exact"
    - "per record: group by record_id - this is what F027 already builds"
  server_cannot: >-
    Per-note size *including its blobs*. That needs to know which hashes a
    note references, which is ADR-0014 r4 and ADR-0001. Client-side only.
  attribution: >-
    A deduplicated blob is charged to every note referencing it. A note's
    figure answers "what does this note hold"; the account figure comes
    from the server and answers "what are you storing". The two do not
    sum, and the UI says so.

orphan_collection:
  rails:
    - "the device's pull came back empty - it has seen everything"
    - >-
      it holds no quarantined or held records. An unreadable record's
      hashes are invisible and would look orphaned (ADR-0024, ADR-0030).
      A *trashed* note is fine - it still carries its list.
    - >-
      the proposal carries the account's observed `seq` and the server
      refuses if `accounts.last_seq` has moved. Per-account seq already
      exists (`SnapshotsRepository.maxSeq`); this is B022's check at
      account scope.
    - >-
      the server refuses a blob younger than a grace window, because a blob
      upload consumes no seq and rail 3 therefore cannot see it.
  self_heal: >-
    A device pins the blobs it attached until they are confirmed stored,
    and re-uploads one the server no longer has. The residual race - a
    device that uploads, goes offline, and pushes after collection ran -
    then costs a round trip instead of an image.
  rejected:
    server_side_refcount: "counting references means reading content_json (ADR-0001)"
    never_delete: >-
      once a quota exists, an account that reaches its ceiling could never
      get back under it.
  note: >-
    A device does not sync all attachments. Every note record it pulled
    carries its own `attachments` list, so a caught-up device knows the
    complete reference set having downloaded zero blob bytes; blob bytes
    are cached lazily, only what it renders.

link_previews:
  shape: "Built, fetched client-side, behind a setting that is off by default."
  why: >-
    Keep fetches previews on Google's servers; this server is blind, so the
    client fetches them and thereby tells that site the user pasted its URL,
    from their IP. `doc/security.md` states what turning it on reveals.
```

## The split

Foundation first; every UI feature depends on A-C.

| | Task | Side | Milestone |
|---|---|---|---|
| A | Blob store: table, upload/download/list/delete, `bytea`, cap, plus the widened metrics | backend | v2 |
| B | Client blob pipeline: crypto, local store, cache, upload queue, the outbox hold | frontend | v2 |
| C | Attachments on the note record: the field, the format bump, the grid in the editor and on the card | frontend | v2 |
| D | Orphan collection: the four rails, the delete call, the sweep | both | v2 |
| E | Add image / take photo | frontend | v2 |
| F | Drawing canvas | frontend | later |
| G | Audio: playback, then recording | frontend | playback v3, recording later |
| H | Link previews, opt-in | frontend | later |

**`F027` is pulled forward into A** and widened to account totals and blob
bytes. It is described as small and self-contained, the blob table is being
built anyway, and counting blobs later means touching the same endpoint
twice. Quota *enforcement* stays `F035`'s.

**Why images and photo make v2 but drawing and recording do not.** v3's
import needs A-C and the ability to display an image; Takeout delivers
drawings as PNG/JPEG, so E's render half carries them. A drawing canvas and
an audio recorder are each comparable in size to the foundation and neither
is needed for an import to be lossless. Keep audio arrives as `.3gp`/`.m4a`,
so **playback** is what v3 needs, in G.

## What preparation did not settle

- **A quota rejection is a new outbox failure mode.** A push or upload
  refused for space needs its own typed hold reason and a surface, not a
  silent stall. It belongs with `F035`, and no task carries it today.
- **Whether the blob store is its own backend slice** or lives in `sync/`.
  ADR-0025 has a slice own its tables, and an attachment has a different
  key, a different shape and its own endpoints - which argues for its own.
  A's preparation decides it.
- **Cache eviction on the device.** Blobs this device attached are pinned
  until confirmed stored; what governs the rest is B's to settle.
- **New dependencies.** E needs a camera and gallery picker, F a canvas, G
  a recorder and a player - none are in `pubspec.yaml`, and Linux desktop
  and web have no camera or microphone. Each task explains its own.
- **ADR-0014 is revised once the work is built**, not before, and the
  revision is D's - it is the last of A-D to land.

# Split, 2026-09-10

**This task is deprecated: the tasks below replace it.** It is kept because
it is the record of the preparation session that settled the design, and
every one of them cites it for the reasoning behind what it inherited.

| Task | Milestone | What it is |
|---|---|---|
| `F068` | v2 | the blob table and the calls over it |
| `F027` | v2 | the metrics endpoint, widened to account totals and blob bytes |
| `F069` | v2 | sealing, caching, uploading, and the outbox hold |
| `F070` | v2 | the reference on the note record, and drawing it |
| `F071` | v2 | orphan collection, the four rails, and ADR-0014's revision |
| `F072` | v2 | add an image, from the camera or the gallery |
| `F073` | v3 | playing an audio attachment, which the import needs |
| `F074` | v4 | the drawing canvas |
| `F075` | v4 | recording audio |
| `F076` | v4 | link previews, behind an off-by-default setting |

**`F027` kept its id rather than being absorbed into `F068`**, because
`F041` names it. It moved to v2, behind `F068`, and its Goal and
Acceptance Criteria grew to cover the account total.

**What no task carries.** A push or upload refused for space is a new
outbox failure mode and needs a typed hold reason and a surface, not a
silent stall. That belongs with `F035`, which is where quota enforcement
stays, and nothing records it there yet.
