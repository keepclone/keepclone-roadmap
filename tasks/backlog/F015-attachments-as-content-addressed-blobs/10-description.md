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
