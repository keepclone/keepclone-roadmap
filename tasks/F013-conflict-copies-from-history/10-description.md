# Conflict copies from retained history

# Abstract

Last-write-wins loses one side silently

# Context

Last-write-wins is the right default and is implemented, but the loser
disappears without a trace.

# Goal

Retained history means that version still exists on the server, so a
conflict copy can be reconstructed after the fact rather than captured at
the moment of loss - fetch the superseded snapshot and materialise it as a
new note the user can compare. Do not start on OT or CRDTs.

# Acceptance Criteria

- A version lost to last-write-wins can be recovered from retained history
  as a conflict copy.
- The copy is an ordinary note the user can compare, keep or discard.
- No OT or CRDT machinery is introduced.

# Evidence

- ADR-0016 - the retained history a copy is reconstructed from
- doc/architecture.md:289 - last-write-wins losing one side, accepted
  deliberately
