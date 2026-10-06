# Log

## Assumptions

- r5 was the only claim in ADR-0020 resting on `package:cryptography`:
  held (`git grep -n -i dart` on the record; the sodium alternative
  names Dart but argues sodium).
- No other page outside `doc/design-notes/` and ADR-0037 gives the Dart
  reason for `p`: held (`git grep` for `parallelism`, `p=1`, `p = 1`
  over `doc`, `core/doc`, `core/crates`).
- `crypto.md:67`'s settled-cost vector is what `tests/argon2id.rs`
  checks: held (the test reads `argon2id.json` and runs the 64 MiB
  entry on its own).
- None of the files differ between `main` and the worktree's own
  branch: held (`git diff --stat main agent1` names none of them).

## Executed with D033, in one session with the maintainer

The maintainer prepared, executed and delegated review and accept in
one sitting. The attacker half of the reason was put to them after
preparation and confirmed before the record was edited.

## Beyond Files to Modify

- `core/doc/architecture/crypto.md`'s trap now also binds
  `core/crates/keepclone-core/src/account/keys.rs`: that is the one
  writer the trap warns, and `cairn context` on it named only the
  secret trap before.

## Review round 1

- The `p=1`/`p=4` timing (116 against 96 ms) did not reproduce: the
  reviewer's repeated runs gave about 95 ms for both, and preparation's
  single run had a cold first call. The record now says about 95 ms at
  both.
- `SETTLED_COST`'s comment now says whose guess gets cheaper.
- r5 kept its id against `schema.yml`'s "never reused after a claim is
  removed": the maintainer's call, recorded in `10-description.md`. A
  new id was tried; `cairn adr check` then refuses ADR-0037's
  `depends_on: ADR-0020#r5`.
- The sodium rejection, a follow-up of the first round, was folded in
  on the maintainer's word, after a check of what holds for the core
  (recorded in `10-description.md`).
- Not changed: the review's note that `00-RULES.md` does not mention
  `## Revisions`; the rule is in `schema.yml` and the maintainer's
  ruling, and the criteria's citation is a nit.
