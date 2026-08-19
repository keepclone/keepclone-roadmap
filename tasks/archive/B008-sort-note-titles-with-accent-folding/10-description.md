# Sort note titles with accent folding

# Abstract

Ärzte files after Zoo

# Context

`NoteSortOrder.title` orders in SQL, with `OrderingTerm.asc(t.title)`
(`note_repository.dart:45`). SQLite's default `BINARY` collation compares
UTF-8 bytes, so that one term gets two things wrong at once:

```
ORDER BY title           →  Arzt, Zebra, Zoo, apple, Ärzte
ORDER BY title COLLATE NOCASE →  apple, Arzt, Zebra, Zoo, Ärzte
```

Every lowercase-initial title lands after every uppercase one, and every
accented title lands after `z`. `NOCASE` folds `A–Z` only. SQLite ships no
collation that fixes both and no ICU, so the rule has to come from this
project.

It already exists. `core/util/name_order.dart` folds case **and** accents —
`Ärzte` → `arzte`, `Straße` → `strasse` — and the label lists sort through it
(`frontend/doc/architecture/labels.md`).
The notes list is the one place that bypasses it, because a Dart comparator
cannot reach inside a drift `orderBy`. The trap on that page names the gap and
its two ways out: a folded sort column, or the list sorted in Dart.

# Goal

Store the fold on the row and let SQL order by it, so the notes list and the
label lists file a name the same way, and the notes list keeps its ordering in
the query.

Decided with the user on 2026-08-19:

- **A stored column, not a Dart sort.** There is no data worth migrating, so
  the column folds into schema version 1 at no cost, and ordering that stays in
  SQL leaves the query paginable later.
- **Untitled notes sort last**, newest edited first — in Keep most notes have
  no title, and untitled-first buries every titled note under them.
- **DIN 5007-1 stands** (`ä` as `a`, not as `ae`). It is what the code, the
  docs and the label lists already commit to, and changing it would move
  labels too.

# Acceptance Criteria

- Under `NoteSortOrder.title`, notes titled `Zoo`, `Ärzte`, `apple`, `Zebra`,
  `Apfel` come back as **Apfel, apple, Ärzte, Zebra, Zoo** — one assertion
  covering both the case fold and the accent fold.
- Untitled notes come after every titled one, most recently edited first, and
  the order is total: two untitled notes sharing an `updatedAt` second do not
  swap between emissions.
- Pinned notes still come first, under this order as under the other two.
- `notes.title_folded` equals `foldName(title)` after every path that writes a
  title: a note created here, a retitle, and a snapshot applied from sync.
- The column cannot be omitted by a new insert — the compiler refuses it.
- Nothing changes on the wire: `title_folded` is absent from `NoteSnapshot`
  and no payload format generation is bumped
  (`doc/adr/0026-payload-format-versioning.md`).

# Evidence

- `frontend/lib/notes/data/note_repository.dart:45` — the SQL ordering term
- `frontend/lib/core/util/name_order.dart` — the rule this view bypasses
- `frontend/doc/architecture/labels.md:78-88` — the trap that names this gap
- `frontend/doc/architecture/persistence.md:28-42` — `documents.preview`, the
  precedent for a locally derived column that never reaches the wire
