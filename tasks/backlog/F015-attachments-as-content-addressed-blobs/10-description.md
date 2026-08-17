# Attachments as content-addressed blobs

# Abstract

Keep exports images, drawings and audio

# Context

ADR-0014 designs attachments as content-addressed encrypted blobs referenced
from note content rather than inlined, and nothing is built.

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
