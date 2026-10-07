# Result

## Commit

Committed under the lead's permission, on branch
`doc/D027-root-docs-on-principles-and-roadmap`, from 484bc7cb:

```text
doc(meta): say where the principles are, and how to find the roadmap

CLAUDE.md and .cairn/cairn.yml said doc/principles/ was empty while
P001 is in it. doc/prototype.md and scope-and-limits.md linked the
backlog at a path outside the repository that does not exist, and
00-RULES.md and the traps schema named doc/roadmap/, which is not
there either. Each now names the roadmap store and the command that
prints where it is.

Closes D027
```

## Summary

Six lines across six files, as the plan names them. `CLAUDE.md` says
the principles are in `doc/principles/`, indexed in its `README.md`.
The cairn configuration's comment says what the directory holds, not
that it is empty. The four roadmap references name the roadmap store
and `roady roadmap store`; none writes a path.

## Acceptance Criteria

- **CLAUDE.md and cairn.yml no longer say the directory is empty;
  CLAUDE.md says where principles are indexed.**
  `git grep -n -e "holds none" -e "records are earned"` hits
  `CLAUDE.md:184` and `.cairn/cairn.yml:13` at 484bc7cb and neither
  on the branch. `CLAUDE.md:183-184` now reads "the frames they fall
  out of are in `doc/principles/`, indexed in its `README.md`".
- **No `keepclone-roadmap` outside `frontend/`, no doc naming
  `doc/roadmap/` as a place that exists.**
  `git grep -n keepclone-roadmap -- . ':!frontend'`: two hits at
  484bc7cb, none on the branch. `git grep -n doc/roadmap -- .
  ':!frontend'`: at 484bc7cb also `doc/adr/00-RULES.md:179`,
  `scope-and-limits.md:79` and `traps/schema.yml:146`; on the branch
  only `traps/schema.yml:114` (the deliberate exclusion) and
  `.vscode/` (editor settings, left alone by the plan).
- **`cairn adr check` is clean.** "no findings".

## Changes

- `CLAUDE.md`: the Decisions paragraph names where principles are
  indexed; the two lines after it rewrapped to 80 columns.
- `.cairn/cairn.yml`: the `principles` comment.
- `doc/prototype.md`, `doc/architecture/scope-and-limits.md`: the
  backlog sentence names the roadmap and the command.
- `doc/adr/00-RULES.md`: `the_work` names the roadmap store.
- `doc/architecture/traps/schema.yml`: the filter description names
  the store's `instructions.md`.

## Tests

`cairn adr check`, `cairn arch check`: no findings. `cairn context` on
the six files: no record or trap binds them. The commit hook ran the
same checks: no findings. No product code changed; no cargo or
flutter run.

## Documentation

This task is documentation. Left alone: `traps/schema.yml:114` and
its prose, `.vscode/`, `frontend/`, `doc/principles/`.

## Follow-up

None filed. Noticed: `traps/schema.yml:119-121` carries a history
sentence ("The store left this repository"), inside the exclusion the
plan kept.

## Steps the lead took over

Status changes, `roady task review`, the store commit. The worked
repository's commit was made here under the lead's permission.
