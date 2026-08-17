# Bring the security and architecture docs in line with shipped e2ee

# Abstract

Docs say encryption is unbuilt; it shipped

# Context

security.md states key management is not built and that every payload
travels as enc:none - plaintext in a wrapper - and repeats it twice more,
including advice to tell anyone you host for that you can read their notes.
Key material, aead-1 and derived record ids are all implemented and
PlaintextSyncCodec is test-only. frontend/doc/architecture.md still
documents the enc:none envelope.

# Goal

Rewrite all of it against the shipped behaviour, keeping the threat model
claims that are still true.

# Acceptance Criteria

- doc/security.md describes key management as built, records as aead-1, and
  record ids as derived from id_key.
- The still-to-build entry for key management and the advice to tell hosted
  users you can read their notes are gone.
- frontend/doc/architecture.md no longer presents the enc:none envelope as
  what the client writes.
- Every threat-model claim that is still true survives, and the on-device
  gaps are still named plainly.

# Evidence

- security.md:9-14,205-227
- frontend/doc/architecture.md:217-221
- sync_codec.dart:115
