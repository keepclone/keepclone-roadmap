# Detect a host that withholds, rolls back or reorders

# Abstract

The blind server is trusted to be honest about order

# Context

The server cannot read notes, but it can lie by omission - withhold a
record, serve an older snapshot, or reorder the log - and nothing detects
it. security.md names this as undefended.

# Goal

Defending it means a client-side chain over the sequence the account has
seen, which is a real protocol addition and needs its own ADR before any
code.

# Acceptance Criteria

- An ADR decides the client-side chain over the sequence an account has
  seen, before any code is written.
- A host that withholds, rolls back or reorders is detectable by the client.

# Evidence

- security.md:210-212
- ADR-0012
