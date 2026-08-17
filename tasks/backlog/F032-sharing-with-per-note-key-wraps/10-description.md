# Sharing with per-note key wraps

# Abstract

Designed in full, built not at all

# Context

encryption.md and ADR-0020 specify sharing through per-note keys wrapped to
a recipient's identity key, and every account has already been generating an
identity keypair that nothing uses.

# Goal

Building it means an invite flow, a recipient-facing wrap, server-side
access control over records that were previously single-account, and a
revocation story. Large, and downstream of everything above it.

# Acceptance Criteria

- A note can be shared through a per-note key wrapped to the recipient's
  identity key.
- An invite flow, server-side access control over records that were
  previously single-account, and a revocation story all exist.
- The identity keypair every account already generates is finally used.

# Evidence

- encryption.md:261-274
- ADR-0020:23-44
