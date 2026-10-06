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
