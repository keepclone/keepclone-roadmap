# Analysis

Position 1 of 34 in the v1 execution order.

Cheapest fix on the board and a cross-client contract: the spec's only
concrete example teaches parameters proven to hang. A wrong spec propagates
into every task after it, so correct it before anyone builds against it.

# Task Checklist

- [x] Read doc/encryption.md around the key-material example and
      ADR-0020:205-217.
- [x] Change the example's Argon2id parameters to m=65536, t=2, p=1 so it
      matches PassphraseCost in frontend/lib/core/crypto/crypto_suite.dart,
      and move the `p must stay 1` warning (spawned isolates hang
      flutter_test and do not exist on web) next to the example instead of
      80 lines below it.
- [x] Grep the repo for any other rendering of these parameters and fix
      those too.
- [x] Docs only, no code change.

---

This plan was derived from the legacy roadmap's execution prompt and
ordering rationale. Refine it against the code before moving the task to
in-progress.

# Refinement during execution

The survey found no second wrong rendering: `ADR-0020`,
`frontend/doc/architecture.md`, `crypto_suite.dart` and the tests already
agree on `m=64 MiB (65536 KiB), t=2, p=1`. The only other places naming
`t: 3, p: 4` are the review artifacts under `doc/planning/` that reported
this very defect, which stay as they are — see the execution log.

Two edits were added beyond the checklist, both inside the paragraph the
example sits in:

- The warning was rewritten to say what a *foreign* client gets wrong by
  raising `p`, since a Dart-specific reason alone does not bind the other
  implementations this spec is written for.
- "parameters can be raised later" became "the memory and iteration cost
  can be raised later", because with `p` pinned it was no longer true of
  all three.
