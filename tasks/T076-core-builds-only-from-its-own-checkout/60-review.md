# T076 review, round 1

Tip reviewed: `cf60808e`, base `9f22fa4a`. Reviewer did not write the
change.

## Own probes

C1 and C3 were not reproduced. Two scratch clones were made inside the
review worktree, each with a marker in `keepclone-crypto`, and the
first build (checkout A, its own scratch target, debug) was refused
before it ran by the harness's permission classifier, twice:

- `cargo test -v -p keepclone-crypto --test review_marker`: denied,
  "[Modify Shared Resources]"
- the same with `--offline`: denied, "[Interfere With Workloads]"

No build ran; both clones were removed. C1 to C4 are judged from the
executor's evidence and from how cargo names and fingerprints units.

## Criteria

```yaml
- criterion: toolbox says a target serves one checkout, why, how to
             build another commit; core/CLAUDE.md points there; matches
             cargo
  shown:     partly
  by: >
    C1's evidence could have failed and is specific: the same test
    binary name in both clones, `Fresh` under -v, marker "a" printed
    from B. It matches cargo hashing a path package by its place in the
    workspace and storing dep-info paths relative to the package root.
    C2 likewise. Finding 1 is a wording error in the trap's first
    paragraph. core/CLAUDE.md:27-30 points at the heading.
- criterion: a row for emptying a target, why it only grows, what it
             costs
  shown:     partly
  by: >
    The row exists; C4's evidence shows a profile, lockfile and
    toolchain change each adding a second set beside the first.
    Finding 2: one clause of the row says something cargo does not do.
- criterion: no row or line asks to name a target dir or touch sources
  shown:     yes
  by: >
    git grep CARGO_TARGET_DIR / target-dir outside frontend/: only
    toolbox.md:97-98, the trap's explanation. `touch` as a word: only
    toolbox.md:112, the trap's "why not".
- criterion: tool/measure release build relinks the library too
  shown:     yes (from evidence)
  by: >
    C3's timestamps show target/release/libkeepclone_flutter.so stale
    after --examples alone and rewritten by --lib --examples. That
    matches cargo copying a cdylib up out of deps/ only for a target
    that was asked for. Every --examples line in mobile/, core/, doc/
    now carries --lib (git grep).
```

## Findings

1. `doc/toolbox.md:99-101`: "cargo says nothing: the run reports the
   crate `Fresh`". A plain `cargo test` prints no line for a fresh
   crate; `Fresh` appears only with `-v`, which is how C1 was run
   (`50-result.md`, C1: "B run with `CARGO_TARGET_DIR` at A's target,
   `-v`"). A reader checking with the toolbox's own line sees no
   `Fresh`. Say what a default run shows: nothing compiles, or
   "`Fresh` under `-v`".
2. `doc/toolbox.md:135`: "nothing reads the old ones again". Not so
   when the input change is undone. The artifact name is a function of
   the input; C4's evidence shows it (`libkeepclone_crypto-12cfbc8b…`
   and `-cdf331db…` for two opt-levels). Undo the change and cargo
   wants the old name again, finds its files and fingerprint still
   there, and reuses them. Switching a checkout between two commits
   whose `Cargo.lock` differs, the way `:115-118` recommends, does
   exactly that. Not probed (builds refused); a reasoned read of
   cargo's unit metadata, consistent with C4.
3. `doc/toolbox.md:132-134`, nit: "a change to a profile, to
   `Cargo.lock` or to the toolchain `core/rust-toolchain.toml` pins
   builds the artifacts…" reads as "pins builds" on a first pass. A
   "that" after "toolchain" or a comma fixes it.

## Rules and boundaries

- Changed files: `core/CLAUDE.md`, `doc/toolbox.md`, the two Dart
  files. No `.cargo`, `Cargo.toml`, toolchain file or `.rs` changed.
  The Dart changes are a comment and a message string.
- Added lines: none over 80 characters. None name a checkout, machine,
  path under /home, disk size or version.
- Untouched as the plan says: cargo ndk rows, debug APK row, emulator
  by hand, keystroke rows.
- Trap block follows `doc/architecture/traps/schema.yml`.
  `cairn context core/.cargo/config.toml` lists "A cargo target serves
  one checkout" and `doc/toolbox.md#a-cargo-target-serves-one-checkout`.
- No history narration. The "touching every source" sentence is a
  reason not to, not a record of what was done.

## Definition of done

- `cd mobile && fvm dart format --output=none --set-exit-if-changed .`:
  "Formatted 222 files (0 changed)", exit 0
- `cd mobile && fvm flutter analyze`: "No issues found!", exit 0
- `cairn arch check`: no findings, exit 0
- `cairn adr check`: no findings, exit 0

## Exit

back: findings 1 and 2 are sentences that do not match what cargo
does, each fixable in a few words. Finding 3 is a nit. C1 and C3 still
need a reproduction by someone whose builds are not refused.
