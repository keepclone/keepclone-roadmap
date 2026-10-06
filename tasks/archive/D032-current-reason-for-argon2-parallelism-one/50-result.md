# Result

## Commit

Two commits on `doc/D032-argon2-parallelism-reason`, shared with
`D033`, both with the maintainer's permission: `2681a4fd` (the change)
and `37bf1931` (the review round), rebased onto the maintainer's
`65c55be8` (U020, U022) on their word so `agent1` can fast-forward.
The review round's message is:

```text
doc(adr): reject sodium for the browser's sake, and fix review findings

Sodium was rejected as little used in Dart and as a native build; no
Dart code encrypts now and the core compiles C everywhere already.
It stays rejected because no maintained Rust build of libsodium
targets the browser's plain WebAssembly.

The p timing was one cold run; ADR-0027's notice was built in F098,
not F127.

D032, D033
```

## Summary

ADR-0020's r5 now gives the core's reason for `p = 1`, and the
*Library* section says what holds for the core, including why sodium
stays rejected. A Revisions entry says why both reasons changed. Two
pages and the `SETTLED_COST` comment give the `p` reason in a sentence
and point at r5. None of them rests the pin, the cost's timing or the
sodium rejection on Dart.

## Acceptance Criteria

- **ADR-0020's r5 and *Library* state the current reason, with a
  Revisions entry.** `git diff b9304ba4 -- doc/adr/0020-key-management.md`
  on the branch: r5 rewritten under its own id (still `empirical`,
  evidence `../../core/doc/architecture/crypto.md`), `revised` gains
  `2026-10-07`; the *Library* section holds one implementation in the
  core, sodium's rejection for the browser target, the cost in the
  wrap, the `p` trap and the core's vector test; a 2026-10-07 entry
  heads `## Revisions` and covers both r5 and sodium.
- **The pages and comment say the same or link r5, with no pure-Dart
  timing.** `git grep -n -E
  "package:cryptography|[Ii]solate|590|pure-Dart|Dart client"` over
  ADR-0020, `doc/encryption.md`, `core/doc/architecture/crypto.md` and
  `keys.rs`: on the base `b9304ba4` 21 hits, among them
  `encryption.md:88-89, 329-330`, `crypto.md:108, 110`, `keys.rs:25`;
  on the change, only ADR-0020's Revisions entries (dated reasoning)
  and `crypto.md:60, 70` (where the vectors came from, not the pin).
  `git grep -n "Dart ecosystem" -- doc/adr/0020-key-management.md`:
  one hit on the base (*Library*:271), none after; the frontmatter's
  alternative wraps the phrase across lines, and the diff shows its
  `rejected_because` replaced.
- **`cairn adr check` is clean.** `no findings`, after each commit.

## Changes

```yaml
doc/adr/0020-key-management.md: r5, revised, the sodium alternative,
  ## Library, ## Revisions
doc/encryption.md: the p paragraph links r5; the suite's cost paragraph
  drops the pure-Dart timing
core/doc/architecture/crypto.md: the p trap gives the core's reason and
  names the crate feature; it now also binds account/keys.rs
core/crates/keepclone-core/src/account/keys.rs: SETTLED_COST comment
```

## Tests

```yaml
cairn adr check: no findings
cairn arch check: no findings
cd core && cargo fmt --check: exit 0
cd core && cargo clippy --all-targets -- -D warnings: exit 0
timing, by probe, not committed: stretch_passphrase at m=65536, t=2,
  release, host laptop: about 95 ms at both p=1 and p=4 over repeated
  runs (review); cargo tree shows argon2 with default features and no
  rayon
```

`cargo test` was not run: the only code change is a comment.

## Documentation

Left alone: ADR-0037 (superseded; its `depends_on: ADR-0020#r5` still
resolves, and the maintainer chose to keep r5's id), ADR-0038:437-439
(its refinement sentence still holds), the dated design notes,
`kdf.rs`'s comment (it still holds).

## Follow-up

None.
