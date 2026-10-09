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
- 2026-10-09 lead, round 1: exit back at 2c9d5f4e, 1 finding (the guard misses a glob re-export and a rename taken from application; both proved), 2 nits (lib.rs:59 reads as history; the commit subject says rename, the four were moved); probes ran (three mutations, two caught), 1696 passed, wasm clean, regeneration clean. Executor resumed.

## Review round 2

- Finding (glob, rename from `application`): fixed in the reading. A
  glob at the root is refused by its path, whatever crate or module it
  comes from, the vocabulary's included: a text reading cannot see what
  a glob brings, and a glob from one of the root's own modules (say
  `account::*`) would bring a doubled name too. A rename is judged by
  the item it names: a name taken from `application` passes only under
  the name it has there. Two fragment tests, each red before the fix
  (`left: []`). The reviewer's two probes put back in `lib.rs`: the
  guard fails with `["keepclone_document::*", "Reply"]`; reverted.
- An entry with a path inside a group (`a::{b::C}`) is now read by its
  last segment. A nested group and a `pub use` inside a macro call stay
  unread; the module doc and `bindings.md` say so.
- Nit, `lib.rs` "comes back": reworded to what the test fails on.
- Nit, commit subject: folded into the one commit, now "move the
  document's note off the crate root"; tip `9ad7ba94`.
- 2026-10-09 lead, round 2: executor closed the glob and the application-rename gaps, amended: 9ad7ba94 (1698 passed, regeneration equal to the base). Lead rebased onto 8d61bb13 (clean): tip fd8b7c14. Same reviewer re-checks at fd8b7c14 with every suite.
- 2026-10-09 lead, round 2: exit accept at fd8b7c14, 0 findings; probes red; 1698 passed, wasm clean, regeneration clean. Accept at fd8b7c14.
