# Enforce the record-id shape in release builds

# Abstract

A documented client-side guarantee is debug-only

# Context

doc/security.md and ADR-0018 state the id-shape property is established
client-side and holds regardless of what the server does. The client-side
half is an assert, which Dart strips from release builds, so in the shipped
app only the server enforces it - the one party the docs say the property
must not depend on.

# Goal

Promote it to a check that throws in all build modes (one regex per queued
record against a 5s debounce), or amend both documents to say the client
half is debug-only.

# Acceptance Criteria

- The record-id shape is enforced in every build mode, not only under assert
  semantics.
- The failure is loud and its exception type deliberate.
- test/sync/record_id_shape_test.dart proves the check holds outside debug
  semantics.
- doc/security.md and ADR-0018 are accurate as written, or amended to say
  the client half is debug-only.

# Evidence

- architecture-and-drift-review.md B2
- snapshot_queue.dart:133-137
- security.md:98-106
- ADR-0018:106-126
