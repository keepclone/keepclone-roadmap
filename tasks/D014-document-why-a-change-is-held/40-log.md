# Log: D014

## Preparation

- The abstract as filed was already false when it was written. The three
  reasons were on `doc/architecture/sync-loop.md` from 610dc761
  (2026-09-17); the task was created 2026-09-22 from `F115`'s preparation,
  which read the frozen `frontend/` page. The task was trimmed to what
  the live page lacks, not cancelled: the entry paths into
  `rejected-permanently`, what is not a hold, and a route from the code
  through `cairn context`.
- `frozen-by-owning-domain` needed no question: `ADR-0028`'s 2026-09-17
  revision already says no domain holds a version.
- The page stays at the root rather than moving under
  `core/doc/architecture/`, as the old criterion asked; veto row 1 says
  why.
