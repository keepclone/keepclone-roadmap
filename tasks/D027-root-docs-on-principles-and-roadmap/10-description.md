# Fix the root docs on principles and on where the roadmap is

# Abstract

`CLAUDE.md` and the cairn configuration say `doc/principles/` is empty
though `P001` is there, and `doc/prototype.md` and
`doc/architecture/scope-and-limits.md` link the roadmap at a path that
has not existed since the board moved out of the repository. A developer
is told there are no principles to follow and is given a dead link to
the backlog.

# Context

## The stale lines, at 484bc7cb

```yaml
CLAUDE.md:183-184:
  "`doc/principles/` is where a frame this project's decisions fall
   out of would go, and holds none yet"
  - P001-one-core-and-a-shell-per-platform.md is there, indexed in
    doc/principles/README.md
.cairn/cairn.yml:13:
  "principles: doc/principles   # empty: the concept is kept, records
   are earned"
doc/prototype.md:96:
  "[`roadmap/`](../../keepclone-roadmap/ROADMAP.md)"
doc/architecture/scope-and-limits.md:78-79:
  "[`doc/roadmap/`](../../../keepclone-roadmap/ROADMAP.md)"
  - the store is the sibling `roadmap/` (`roady roadmap store`), and
    CLAUDE.md's rule is to ask the command rather than write the path
found in this preparation, the same dead path:
  doc/adr/00-RULES.md:179: "the_work: doc/roadmap/tasks/"
  doc/architecture/traps/schema.yml:146: "the one
    doc/roadmap/instructions.md already applies"
```

## Not here

- **`doc/architecture/traps/schema.yml:114`**, the exclusion
  `doc/roadmap/tasks/**`: its own text says it stays on purpose.
- **`.vscode/`** maps a schema at `doc/roadmap/`: editor settings, not
  a doc.
- **`doc/architecture/deployment.md`'s base-path proxy claim** stayed
  with `F117` (done).
- `D024` and `D026` edit other files.

## Decided, open to veto

- The roadmap link names the store in words and gives the command
  (`roady roadmap store`), as CLAUDE.md does, instead of a path.
- The two lines found in this preparation are fixed here.

# Goal

Every root page says what `doc/principles/` holds, and none points at a
roadmap path that does not exist.

# Acceptance Criteria

- `CLAUDE.md` and `.cairn/cairn.yml` no longer say the principles
  directory is empty; `CLAUDE.md` names `P001` or says principles exist
  and where they are indexed.
- `grep -rn keepclone-roadmap` outside `frontend/` finds nothing, and
  no doc outside `frontend/` names `doc/roadmap/` as a place that
  exists (the traps exclusion aside).
- `cairn adr check` is clean.

# Evidence

- `CLAUDE.md:183-184`, `.cairn/cairn.yml:13`, `doc/prototype.md:96`,
  `doc/architecture/scope-and-limits.md:78-79`,
  `doc/adr/00-RULES.md:179`, `doc/architecture/traps/schema.yml:146`
  (at 484bc7cb)
- `doc/principles/P001-one-core-and-a-shell-per-platform.md`
- Found in `F117`'s preparation, 2026-09-26
