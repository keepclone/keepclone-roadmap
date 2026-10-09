# T076 result

## Commit

Committed on `doc/T076-core-builds-only-from-its-own-checkout`, cut
from `9f22fa4a`, rebased by the lead onto `58f8009c` with no
conflict, under the lead's permission. Tip `494b8963`; the first
commit, `6646d7ac`, carries the footer:

```text
doc(core): say why a core build trusts only its own checkout's target

A target borrowed from another checkout hands its builds and test runs
code the other checkout compiled: artifact names do not carry the
checkout, and freshness reads this checkout's source times, so cargo
reports Fresh and runs the other binary. Nothing in the repository
said so. The toolbox holds it as a trap bound to the cargo config,
with how to reach another commit by git switch, and a cargo clean row
for a target that only grows.

The tool/measure release build was two lines, and running only the
--examples one left the release library stale; one line with --lib
writes both.

Closes T076
```

The second, `494b8963`:

```text
doc(core): say what a borrowed target's run prints, and that old builds return

For T076. A plain cargo run prints no line for an up-to-date crate;
only -v says Fresh. And a target's old outputs were called unread,
while cargo reuses them whenever their inputs come back.
```

Steps the lead's brief took over: the status changes (`roady task
start`, `roady task review`), the store commit, and the build slot
(veto 7: every build ran in scratch clones inside the worktree, removed
before the hand-back).

## Summary

Words only, in four files. `doc/toolbox.md` gains a trap heading "A
cargo target serves one checkout", bound to `core/.cargo/config.toml`,
at the top of the core rows; a `cd core && cargo clean` row after it;
a pointer in the `cargo test` row. `core/CLAUDE.md` points to the trap
under its three gate lines. The `tool/measure` release build is one
line, `cargo build --release -p keepclone-flutter --lib --examples`, in
both rows and in the two Dart comments and the failure message that
named the old line.

## Acceptance Criteria

Every claim was shown on the pinned toolchain (1.98.1) in two scratch
clones of this worktree, A and B, each with its own `core/target`.
B was cloned and edited first, A after; both carry an identical
`keepclone-crypto/tests/t076_marker.rs` printing a lib constant
`CHECKOUT_MARKER` ("a" in A, "b" in B) and `env!("CARGO_MANIFEST_DIR")`.

- **The toolbox says a target serves one checkout, why, and how to
  build another commit; `core/CLAUDE.md` points there; it matches
  cargo.**
  - C1, the trap is real. A built its test (`marker=a`, A's path).
    B run with `CARGO_TARGET_DIR` at A's target, `-v`: `Fresh
    keepclone-crypto v0.1.0 (…/T076-scratch-b/…)`, no `Compiling`
    line, then ran `…/T076-scratch-a/core/target/debug/deps/
    t076_marker-fe6bc062a940cc75` and printed `marker=a
    manifest_dir=…/T076-scratch-a/…`. Control, B with its own target:
    `marker=b`, B's path, and the same binary name
    `t076_marker-fe6bc062a940cc75` — the name does not carry the
    checkout. It could have failed: had cargo keyed artifacts or
    freshness by checkout, B's borrowed run would have compiled and
    printed `b`.
  - C2, switching a checkout by git. B committed `marker=b` (259677df)
    then `marker=b-second-commit` (cc3e20b4) in its own clone. Run at
    the second commit: `Compiling keepclone-crypto`, `b-second-commit`.
    `git switch --detach 259677df`: `Compiling keepclone-crypto`, `b`.
    `git switch --detach cc3e20b4`: `Compiling keepclone-crypto`,
    `b-second-commit`. No touch, no `CARGO_TARGET_DIR`.
  - `core/CLAUDE.md` lines 27-30 name the toolbox heading.
  - C5: `cairn context core/.cargo/config.toml` lists "A cargo target
    serves one checkout" and `doc/toolbox.md#a-cargo-target-serves-
    one-checkout` beside the two wasm traps; on the base it listed only
    the wasm two. `cairn arch check`: no findings.
- **A row for emptying a target, why it only grows, what it costs.**
  The `cd core && cargo clean` row. C4, in A's target: after a
  `[profile.dev] opt-level = 1`, `target/debug/deps` held two of every
  rlib (`libkeepclone_crypto-12cfbc8b…` and `-cdf331db…`) and two
  `t076_marker` binaries; `cargo clean`: "Removed 1196 files,
  354.1MiB total", no `target` left. Rebuilt, then `cargo update
  --offline -p itoa --precise 1.0.15`: `itoa`, `serde_json`,
  `keepclone_crypto` and the test binary each had a second file beside
  the first. Then `cargo +1.98.0` (the other installed 1.98): a third
  `libkeepclone_crypto-87c49620…` beside the two. Old outputs are
  reused when their inputs return (round 2, scratch clone C): a cold
  build compiled 52 crates, the `itoa` downgrade 3, and `git restore
  core/Cargo.lock` then a build 0.
- **No row or line asks to name a target or touch sources.** `git grep
  -n -i -e CARGO_TARGET_DIR -e target-dir -e touch -- doc/toolbox.md
  core/CLAUDE.md`: the only hits are the trap's own explanation and
  "touches no network"; there was no such row on the base either, so
  this criterion holds the line rather than moving it.
- **The `tool/measure` release build relinks the library too.** C3,
  release, in B: cold `cargo build --release -p keepclone-flutter`,
  then `--examples`; `.so` 11:24:42, example 11:25:02. Edit to the
  crypto lib at 11:25:16, `--examples` alone: compiled crypto, sync,
  core and flutter; example 11:25:41, `target/release/
  libkeepclone_flutter.so` still 11:24:42 while `target/release/deps/
  libkeepclone_flutter.so` was 11:25:35. Edit at 11:25:59, `--lib
  --examples`: example 11:26:23, `.so` 11:26:17. The toolbox's row
  says why.

## Changes

- `doc/toolbox.md`: the trap heading and its `trap:` block; the `cargo
  clean` row; one paragraph in the `cargo test` row; the `tool/measure`
  row's release build as one line; the second device's row retitled to
  the one line, saying it writes the library too and why `--lib` is
  needed.
- `core/CLAUDE.md`: a paragraph under the gate lines pointing at the
  trap; the next line rewrapped to 80 characters.
- `mobile/tool/measure/support/measure.dart`: the `_secondDevice`
  comment and the failure message name the `--lib --examples` line.
- `mobile/tool/measure/core_bridge_test.dart`: the doc comment's build
  lines.

## Tests

- `cd mobile && fvm dart format --output=none --set-exit-if-changed .`:
  "Formatted 222 files (0 changed)", exit 0.
- `cd mobile && fvm flutter analyze`: "No issues found!", exit 0.
- `cairn arch check`: no findings, before and after the scratch
  clones were removed.
- `cairn context core/.cargo/config.toml`: the new trap listed.
- No core gate: no Rust file changed. `fvm flutter test tool/measure`
  not run (comments and one message string).
- Disk: `df -h /` 156G free before, 152G with the scratch built (A
  536M, B 979M), 154G after removal; other builds on the machine move
  the figure, the scratch held about 1.5 GB.

## Documentation

Updated as above. Left alone: the `cargo ndk` rows (veto 6), the debug
APK row's stale-library paragraph (`T114`), no ADR (veto 9), the lead's
notes (veto 8).

## Follow-up

None filed. "Noticed" in the plan stands: `ANDROID_NDK_HOME` unset in
an agent's shell (veto 6).

Folded in: `core/CLAUDE.md`'s line on the live sync tests was 86
characters, rewrapped.
