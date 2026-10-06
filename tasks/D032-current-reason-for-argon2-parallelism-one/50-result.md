# Result

## Commit

`30b3ae7f` on `doc/D032-argon2-parallelism-reason`, shared with `D033`
(committed with the maintainer's permission):

```text
doc(adr): give argon2's p=1 a reason of its own, and no dart client as status

ADR-0020 and the pages after it rested p=1 on package:cryptography's
isolates, a library no app runs. The core computes lanes one after
another on every device, so more of them cost the device the same,
make a guess cheaper for an attacker, and a writer with threads would
set a cost the slowest reader pays alone.

ADR-0027 and ADR-0041 gave the frozen Dart client as their built
status, which a reader now takes for the Flutter shell; they say what
the core and the shells build instead.

Closes D032, Closes D033
```

## Summary

ADR-0020's r5 now gives the core's reason for `p = 1`, and the
*Library* section says what holds for the core. A Revisions entry says
why r5 changed. Two pages and the `SETTLED_COST` comment give the same
reason in a sentence and point at r5. None of them rests the pin, or
the cost's timing, on `package:cryptography`.

## Acceptance Criteria

- **ADR-0020's r5 and *Library* state the current reason, with a
  Revisions entry.** `git diff b9304ba4 30b3ae7f --
  doc/adr/0020-key-management.md`: r5 rewritten (still `empirical`, its
  evidence now `../../core/doc/architecture/crypto.md`), `revised` gains
  `2026-10-07`, the *Library* section keeps one implementation in the
  core, the sodium paragraph, the cost in the wrap, the `p` trap and the
  core's vector test; a 2026-10-07 entry heads `## Revisions`.
- **The pages and comment say the same or link r5, with no pure-Dart
  timing.** `git grep -n -E
  "package:cryptography|[Ii]solate|590|pure-Dart|Dart client"` over
  ADR-0020, `doc/encryption.md`, `core/doc/architecture/crypto.md` and
  `keys.rs`: on the base `b9304ba4` 21 hits, among them `encryption.md:88-89, 329-330`,
  `crypto.md:108, 110`, `keys.rs:25`; on the change, only ADR-0020's
  Revisions entries (2026-10-07, 2026-09-16, 2026-09-15, dated
  reasoning) and `crypto.md:60, 70` (where the vectors came from, not
  the pin).
- **`cairn adr check` is clean.** `no findings`, after the change.

## Changes

```yaml
doc/adr/0020-key-management.md: r5, revised, ## Library, ## Revisions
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
probe, in preparation, not committed: stretch_passphrase at m=65536,
  t=2, release, host: p=1 116 ms, p=4 96 ms; cargo tree shows argon2
  with default features and no rayon
```

`cargo test` was not run: the only code change is a comment.

## Documentation

Left alone: ADR-0037 (superseded; its `depends_on: ADR-0020#r5` still
resolves), ADR-0038:437-439 (its refinement sentence still holds), the
dated design notes, `kdf.rs`'s comment (it still holds).

## Follow-up

- ADR-0020's rejected alternative, `sodium`, is argued in Dart terms
  ("far less exercised in the Dart ecosystem", build hooks), in its
  frontmatter and its *Library* paragraph. Whether the rejection holds
  for a Rust core is the maintainer's to say; not filed, named here
  and in chat.
