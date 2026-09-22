# Count what deleting a note takes from the copies that forked off it

# Abstract

The Dart client counted the copies whose history depends on a note
before it was deleted for good, and the core answers no such question —
so the warning `F061` built has nothing to draw on.

# Context

```yaml
frontend/lib/notes/domain/note_service.dart:1233-1256
  countHistoryDependentsOf, over liveDependentsByAncestor(forkEdges())
core/crates/keepclone-core/src
  nothing equivalent: no dependants query, no fork-edge query
```

`F061` shipped the sentence a person reads before emptying the trash —
what this delete takes from the copies that forked off the note. The
core-backed shells cannot say it, and `F120` builds the trash screen
that needs it.

The count means something slightly different now. Under `ADR-0040` a
copy carries its own document with its own history to the horizon, so
what a delete actually takes from a copy is a question to answer rather
than to port: the old query counted snapshot ancestry, and the new
answer is about what the copy can still render.

# Goal

A shell can say what a delete costs the copies that came from the note,
and the sentence is true under the CRDT.

# Acceptance Criteria

- What a fork copy actually loses when its ancestor goes is
  established, under `ADR-0040`'s documents rather than snapshots, and
  written down.
- The core answers the count for a note, and for a set of notes, so a
  trash screen can ask once.
- A core test forks a note, deletes the ancestor and asserts both the
  count and what the copy can still render.
- `cd core && cargo test` is clean.

# Evidence

- `F118`'s preparation — nothing in the core counts what a fork copy
  would lose
- `frontend/lib/notes/domain/note_service.dart:1233-1256` — what the
  Dart client answered
- `F061` — the sentence this feeds
- `F120` — the trash screen that will ask
- `ADR-0027`, `ADR-0040`
