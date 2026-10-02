# Fix the root docs on principles and on where the roadmap is

# Abstract

`CLAUDE.md` and the cairn configuration say `doc/principles/` is empty
though `P001` is there, and `doc/prototype.md` and
`doc/architecture/scope-and-limits.md` link the roadmap at a path that
has not existed since the board moved out of the repository. A developer
is told there are no principles to follow and is given a dead link to
the backlog.

# Context

## The stale lines, at ebeff18

```yaml
CLAUDE.md:181-183:
  "`doc/principles/` is where a frame this project's decisions fall
   out of would go, and holds none yet"
  - P001-one-core-and-a-shell-per-platform.md is there
.cairn/cairn.yml:13:
  "principles: doc/principles   # empty: the concept is kept, records
   are earned"
doc/prototype.md:94:
  "[`roadmap/`](../../keepclone-roadmap/ROADMAP.md)"
doc/architecture/scope-and-limits.md:90:
  "[`doc/roadmap/`](../../../keepclone-roadmap/ROADMAP.md)"
  - the store is the sibling `roadmap/` (`roady roadmap store`), and
    CLAUDE.md's rule is to ask the command rather than write the path
```

## Not here

- **`doc/architecture/deployment.md`'s base-path proxy claim**, argued
  from the Dart `ApiClient` joining its paths onto the base URL: `F117`
  rewrites that page and its plan (step 9) checks the claim against the
  core's `Http` before carrying it over, filing a task if it does not
  hold. It stays there.
- `D024` (the ADR index table) and `D025` (the v2.0 milestone's title,
  store-only) are other files; neither scope fits these lines.

## Overlap with F117

`F117` edits `CLAUDE.md` (lines 11, 24, 57, 78-81, 103, 132),
`.cairn/cairn.yml` (21-27), `doc/prototype.md` (76, 87-91, 110-111) and
`scope-and-limits.md` (29): the same files, other lines. Executed after
`F117`, this rebases on it; the lead may instead hand these four lines
to `F117`.

## Open questions

- The roadmap link: name the store in words and the command
  (`roady roadmap store`), as CLAUDE.md does, or drop the sentence?

# Goal

Every root page says what `doc/principles/` holds, and none points at a
roadmap path that does not exist.

# Acceptance Criteria

- `CLAUDE.md` and `.cairn/cairn.yml` no longer say the principles
  directory is empty; `CLAUDE.md` names `P001` or says principles exist
  and where they are indexed.
- `grep -rn keepclone-roadmap` outside `frontend/` finds nothing.
- `cairn adr check` is clean.

# Evidence

- `CLAUDE.md:181-183`, `.cairn/cairn.yml:13`, `doc/prototype.md:94`,
  `doc/architecture/scope-and-limits.md:90` (at ebeff18)
- `doc/principles/P001-one-core-and-a-shell-per-platform.md`
- `F117`'s `30-plan.md`, the Analysis table and step 9
- Found in `F117`'s preparation, 2026-09-26
