- 2026-10-09 lead: prepared with no signal (the collision is latent: the generator does not follow the re-export; a guard test makes it fail). Ready and started the same day in slot agent2.

## Execution (agent2, branch refactor/T064-duplicate-type-names-risk-wrong-binding at e5cdb09b)

Lead's brief took over: the status commands (no `roady task start` or
`review` run here), the store commit, and the code commit (permission
passed by the lead).

Assumptions, checked before the first edit:

- Root importers of the four: held. A grep of `keepclone_core::` paths
  and every multi-line `use keepclone_core::{` block under `core/`
  (crates, bindings, playground) finds only `tests/application.rs`,
  `account_sync.rs`, `application_copies.rs`,
  `application_delete_race.rs`. `playground/` does not depend on
  `keepclone-core`.
- Root names equal to a messages type name: held. Of the 52 top-level
  types in `messages.rs`, only `Mark`, `Heading`, `Note`, `Line`,
  `Phase`, `NoAccountCause` are root names; the last two come from
  `pub use application::{…}`, which re-exports `messages`.
- B179 and B167: held. `fix/B179-…` is still at e5cdb09b.
  `bb3f5756` adds no line naming `keepclone_core::`, and the two test
  files it touches import the messages' `Note` from `application`.
- Base collision list: held. The base regeneration's unfiltered
  `randomly pick one` keys are `Account`, `Storage`, `Enrolment`,
  `SecureStore`; the toolbox's perl filter prints nothing.

Base generated files (9, from the repository root after a
regeneration that left `git status` clean):
`find core/bindings/flutter/src/frb_generated.rs
mobile/packages/keepclone_core/lib/src/rust -type f -exec md5sum {} +`,
kept in the scratchpad as `T064-md5-base.txt`.

Plan corrections:

- `bindings.md` and `account_api`'s comment both said the shells' seven
  "stay at the crate root". They do not: the shells reach them through
  `application`, and no root re-export names them. Both sentences now
  say where they are.
- `core/doc/slices/application/meta.yml`'s document edge said the crate
  re-exports "the note model ... for a shell to render" — a doc the
  change made false, not in Files to Modify. Corrected.
- The guard is a text read (`tests/root_names.rs`), in the manner of
  `vocabulary_stubs.rs`. A compile-time glob probe was not taken: it
  needs the names listed by hand, so it would not catch a new one.

Red run: with the base's root re-export of the four put back, the guard
named `["Heading", "Line", "Mark", "Note"]` and not `Phase` or
`NoAccountCause`. Reverted before the gate.

B179's `30-plan.md` names none of the files this change touches.
- 2026-10-09 lead: executor hand-back at 2c9d5f4e (1696 passed; guard red with the old re-export; regeneration twice equal to the base). Review round 1 at 2c9d5f4e in agent2.
