# Correct the Argon2id example in the encryption spec

# Abstract

The spec's only concrete example is wrong

# Context

doc/encryption.md's key-material example says m 65536, t 3, p 4; the code
and ADR-0020 use m 65536, t 2, p 1, with p must stay 1 as a recorded trap
(spawned isolates hang flutter_test and do not exist on web). The document
is written to be reproducible by a client in another language and that
example is its only concrete rendering, so a second implementation would
ship the parameters proven to hang.

# Goal

Fix the example and put the warning beside it, not 80 lines below.

# Acceptance Criteria

- The key-material example's Argon2id parameters match PassphraseCost in the
  client.
- The 'p must stay 1' warning sits beside the example, not 80 lines below
  it.
- Every other rendering of these parameters in the repo agrees.
- No code changes.

# Evidence

- architecture-and-drift-review.md B6
- inventory.md B9/D16
- encryption.md:74-76
- crypto_suite.dart:34-39
- ADR-0020:205-217
