# Retire 'materialized' as the word for the client's domain tables

# Abstract

The vocabulary claims a derivation that runs the other way

# Context

Around 52 occurrences of "materialized" describe the client's `notes`,
`documents`, `labels` and `settings` tables. In database and CQRS usage the
word means **derived and stored** — a projection of some log. Here the
arrow points the other way for everything the client writes, and one
comment says so outright:

> `snapshot_queue.dart:32` — "reads the materialized rows back at flush
> time to build the payload"

The tables are the *source* of that derivation, not its result. The editor
writes them on every keystroke and `SnapshotQueue._assemble` reads them to
build the record. There is no local event log at all: a pulled record is
applied as a blind overwrite and discarded, and history lives on the server
([ADR-0016](../../../adr/0016-snapshot-cadence-and-retention.md)).

So the word imports event-sourcing semantics the client does not have, and
it misdescribes the direction of the one derivation that does exist. That
is not hypothetical damage: the inverted reading came up in design
discussion on 2026-08-09 as an argument for restructuring the client
around a local change log, resting on the vocabulary rather than on the
code.

The repo already owns a better term.
[ADR-0018](../../../adr/0018-records-on-the-wire.md) calls them "real
semantic tables" and states the counterweight this task protects: the
record abstraction lives only at the wire boundary, and day-to-day feature
work never sees a record.

# Goal

Say "domain tables" (or the specific rows) where the client's own tables
are meant, and keep "materialize" only where a record genuinely is being
turned into rows — the inbound apply path — so the vocabulary stops
implying a log the client does not keep.

# The rule

- **Default: "domain tables"**, or name the rows — "the `notes` row", "the
  note's own rows". Use this wherever the tables are read from, written by
  a repository, or assembled into a payload.
- **Keep "materialize" for the inbound apply path only**, where an
  arriving record is turned into rows and the derivation really does run
  that way — for example
  [ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md)'s
  "materialized rows holding half a version".
- **Leave ADR-0001 alone.** "No server-side materialized copy of a note"
  uses a different and correct sense: no readable copy, as opposed to no
  projection.
- **Never let the word imply the tables derive from a local log.** There
  is no local log.

# Acceptance Criteria

- Every occurrence outside the inbound apply path is replaced per the rule
  above, in code comments and in `doc/`.
- `doc/architecture.md`, `doc/security.md` and
  `frontend/doc/architecture.md` read consistently with the rule.
- ADR prose is corrected as wording only: no decision content changes, and
  no `## Revisions` entry is edited, since those are the historical
  record. ADR-0001 is untouched.
- Task files under `doc/roadmap/tasks/` are left alone — they record what
  was written at the time, and `50-result.md` / `40-log.md` are history.
- One sentence in `frontend/doc/architecture.md` states the direction
  plainly: the domain tables are primary, the snapshot is assembled from
  them, and the client keeps no local log.
- No code identifier changes; this is comments and prose only.
- `fvm flutter analyze` clean and `fvm flutter test` green — the sweep
  must not touch behaviour.

# Evidence

- `frontend/lib/sync/data/snapshot_queue.dart:32` — the inversion, stated.
- `frontend/lib/notes/data/note_repository.dart:10,190` — "materialize,
  then queue", where the row is primary.
- `doc/adr/0018-records-on-the-wire.md` — "real semantic tables", the
  better term and the counterweight it protects.
- `doc/adr/0001-server-never-reads-note-content.md:8` — the different,
  correct sense that stays.
- Discussion of 2026-08-09, where the inverted reading was used as an
  argument for a design the code does not support.
