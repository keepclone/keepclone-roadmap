# Plan

## Open to veto

| Default | Why | Alternative |
|---|---|---|
| Name the roadmap in words and give `roady roadmap store` | CLAUDE.md: "Ask where it is rather than writing the path down"; README.md:70 does the same | Drop the two sentences |
| Fold in `00-RULES.md:179` and `traps/schema.yml:146` | Same dead path, one line each, found here | File them separately |
| CLAUDE.md says where principles are indexed, not which exist | The index is `doc/principles/README.md`; a list here would drift like D024's | Name `P001` in the sentence |
| `.vscode/` left alone | Editor settings, not a doc | Fix its schema mapping here |

## Analysis

```yaml
CLAUDE.md:182-186: says doc/principles/ "holds none yet"; P001 is there
.cairn/cairn.yml:13: comment says the directory is empty
doc/prototype.md:96: dead link ../../keepclone-roadmap/ROADMAP.md
doc/architecture/scope-and-limits.md:78-79: same dead link
doc/adr/00-RULES.md:179: the_work: doc/roadmap/tasks/
doc/architecture/traps/schema.yml:146: doc/roadmap/instructions.md
F117: done, so none of its edits are pending in these files
```

## Implementation Strategy

Exact replacements (keep 80-column wrapping):

```text
CLAUDE.md 183-184, "...indexed in `doc/adr/README.md`;" then:
  the frames they fall out of are in `doc/principles/`, indexed in its
  `README.md`. Read the index before starting work — ...
.cairn/cairn.yml:13:
  principles: doc/principles   # the frames decisions fall out of
doc/prototype.md:96:
  The whole backlog, ordered, is on the roadmap, a directory beside
  this repository: `roady roadmap store` prints where it is.
scope-and-limits.md:78-79:
  The client half of this work is tracked with the rest of the backlog
  on the roadmap (`roady roadmap store` prints where it is).
00-RULES.md:179 (keep the column):
  the_work:                        the roadmap store (`roady roadmap store`)
traps/schema.yml:146-147:
  That is the whole filter, and it is the one the roadmap store's
  instructions.md already applies when it routes a fact out of a task log.
```

## Files to Modify

The six lines above, nothing else in those files.

## Task Checklist

1. Check the assumptions below.
2. Make the six replacements.
3. Run the checks under Definition of done.

## Boundaries

- `traps/schema.yml:114`, the `doc/roadmap/tasks/**` exclusion, stays:
  its text says why.
- `frontend/`, `.vscode/` and `doc/principles/` are not touched.
- No other line of `doc/adr/00-RULES.md`. `D024` and `D026` edit
  `doc/adr/README.md`, ADR-0018 and ADR-0028, not this file: no
  shared file, any order.
- No history narration ("has moved", "no longer in this repository").

## Definition of done

Checks: `cairn adr check`, `cairn arch check`, `cairn context` on each
file changed, `grep -rn keepclone-roadmap` and `grep -rn doc/roadmap`
outside `frontend/`.

Assumptions about the tree:

- `P001` is the only principle in `doc/principles/`.
- `keepclone-roadmap` occurs only in the two docs above, outside
  `frontend/`.
- cairn reads only the key in `.cairn/cairn.yml:13`, not the comment.

## Risks

- `doc/roadmap` in `traps/schema.yml:114` stays a hit for the grep;
  it is the deliberate exclusion.
