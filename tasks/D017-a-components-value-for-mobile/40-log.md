# Log — D017

## Baseline (store at c25bd82, before any edit)

```yaml
git status --short:
  - " M T068's 00-meta.yml"     # another executor's status line
  - " M T073's 00-meta.yml"     # the same
  - "?? T068's 40-log.md"
  - "?? T073's 40-log.md"
files carrying frontend in components: 357   # 341 tasks + 16 epics
  block "  - frontend":              337 tasks + 16 epics
  "components: [frontend]":          3 tasks
  "components: [backend, frontend]": 1 task
files carrying mobile:               0
meta files scanned:                  370     # 354 tasks + 16 epics
roady task check:   no findings
roady roadmap status: exit 0
cairn arch check:   exit 0, 10 notices (unused may_depend_on in core)
slices README:      line 39 still says "also what the roadmap's ..."
```

The counts match the preparation's at 1132b75 exactly: nothing was
filed between preparation and execution. The snapshot of `tasks/` and
`epics/` was taken into the executor's scratch directory at this point.

## Execution

- The schema.yml rule text carries one sentence beyond the plan's
  text, from the lead: the core has no value of its own, and a core
  task takes `frontend` because it reaches every shell. This settles
  the plan's "core tasks read as mobile" risk for new tasks; existing
  core tasks still become `mobile`, by the maintainer's no-judgement
  rule.
- Between the baseline and the rewrite, B095's executor started; its
  meta file was clean at the rewrite, so B095 simply got the rewrite
  like any other task. T073 gained an untracked 50-result.md during
  execution. None of those files was touched beyond the components
  line.
- The status of this task was not set to `in-progress` by hand: the
  edit was refused by the session's permission guard, and the lead
  owns the store's transitions for this batch.
