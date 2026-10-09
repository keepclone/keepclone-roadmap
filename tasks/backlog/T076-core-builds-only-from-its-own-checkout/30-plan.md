# T076 plan

## Open to veto

Prepared under a lead at `47b4f5ec` (main), with no maintainer in the
session. Each row is the default taken; the task follows it unless the
maintainer says otherwise. Row H1 below is not a default.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | The repository's change is words: a paragraph with a trap in `doc/toolbox.md`, one line in `core/CLAUDE.md`. No cargo config, profile, script or Rust change | Nothing in the repository shares a target; the sharing is a practice outside it (Analysis). A doc that says why a borrowed target lies, and the practice changed (H1), remove the cause | A guard or tripwire that makes a borrowed target fail (Implementation Strategy, rejected shapes) |
| 2 | The claim sits once, as a heading with a `trap:` block, at the top of the core's rows in "Is the code still good?" (before `cargo fmt --check`), binding `core/.cargo/config.toml`; the `cargo test` row and `core/CLAUDE.md` point to it | `config.toml` is where a shared `build.target-dir` would be written, so `cairn context` shows the trap to whoever is about to write it; the toolbox is the page that says where a build lands. `doc/` is a scanned root | A new page `core/doc/architecture/building.md`, indexed from `core/doc/architecture.md` |
| 3 | The doc gives one way to build another commit without a cold target: switch the checkout that owns a built target (`git switch --detach <sha>`). It also says a target moved into another checkout needs one forced rebuild of the workspace crates first | git rewrites the files that differ, and their new times are what cargo's freshness check reads; a moved target is the same trap once | Name only the switch, and say nothing about moving a target |
| 4 | Fold in `B137`'s finding: the `tool/measure` row's two release lines become one build that writes both the library and the second device; the second device's own row, `measure.dart`'s comment and failure message and `core_bridge_test.dart`'s comment say the same | The same symptom (a check run on code the tree did not just compile), one line in a row this task's page holds, and the test's own comment shows the line that left the library stale | Leave it to a toolbox batch, or to `T114` |
| 5 | `ANDROID_NDK_HOME` unset in an agent's shell (`T100`, `B149`) is not folded in | Nothing stale is built; the fix needs a way to read `flutter.ndkVersion` from Flutter's pin without writing the version into a doc, which is a question of its own | A line in the `cargo ndk` row giving that command |
| 6 | The evidence runs on the host, in scratch worktrees with a scratch target, building the smallest crate that shows each claim. No slot target is borrowed, cleaned or moved; no device | Reproducing the trap in a slot's target would leave that target serving the scratch worktree's code to the next agent (Risks) | Reproduce it in a slot and force a rebuild there afterwards |
| 7 | The lead's memory note and cairn's `milestone-lead` skill are not edited by the executor. Its result carries the replacement for the note's "Cargo targets" lines; the lead applies it at the accept | Both are outside this repository and the store; the note is the lead's, the skill is cairn's | The executor edits the memory note |
| 8 | No ADR and no ADR edit. `ADR-0010` (toolchains pinned in the repository) is untouched: no pin moves | Where a build lands on one machine is a working practice, not a decision about the system | An ADR "a cargo target serves one checkout" |
| 9 | `components` stays `meta`; the two Dart files of row 4 change comments and one failure message only | No Dart behaviour changes | Add `mobile` |

## Held for the maintainer

**H1. Who builds the core where.** Signals: wide scope (every core
task's builds, executor and reviewer alike), and the maintainer's own
checkout and disk.

Today a lead gives an agent a fresh worktree and lends it one of two
built targets through `CARGO_TARGET_DIR`: `agent2/core/target` and
`keepclone/core/target`, the maintainer's main checkout. The agent then
touches every `.rs` file before each build. The disk is at 98%
(25 GB free); a built target is about 20 GB; the two lent targets hold
90 GB and 85 GB, most of it old builds (`agent2`'s `debug/deps` holds 67
builds of `keepclone-core`).

| Option | What it costs | What it buys |
| --- | --- | --- |
| **A. A target is used only from the checkout it sits in.** An agent that builds the core works in a checkout that has a built target (a "slot": `agent2`, `agent3`), switched to its commit with `git switch --detach`, one agent per slot, as today | The lead's briefs change: core executors and reviewers work in a slot rather than a harness worktree. A second slot needs a target in `agent3`, about 20 GB the disk does not have until a lent target is cleaned (`cargo clean` in `agent2` and one rebuild there) | Correct by cargo's own rules; no touch, no `CARGO_TARGET_DIR`; `tool/measure`'s and `jniLibs/`' default paths work without overrides; the maintainer's checkout is no longer lent |
| B. Each worktree builds its own target | A cold build per executor and per reviewer, about 20 GB each while it lives; with five agents, about 100 GB the disk does not have, unless the debug profile is cut (less debug info), which is a change to every developer's build | Agents stay in harness worktrees |
| C. Keep lending targets, and make cargo rebuild the workspace crates when the checkout changes (an environment variable naming the checkout, read in every crate so cargo tracks it) | A line in every crate that exists only for cargo, resting on how this cargo version tracks such variables; nothing a reader would guess | Nothing about the practice changes |

**Recommendation: A.** It is the only option that needs neither disk
the machine lacks nor a mechanism a reader would not guess. The plan
below is written for A. Under B the doc's paragraph says "each checkout
builds its own" and AC 2 needs a disk budget; under C the task becomes
core code and is re-planned.

What A leaves to the lead, outside this task's diff: which checkouts
are slots, cleaning `agent2`'s target to make room for `agent3`'s, and
the memory note (veto row 7). The maintainer's checkout's target is
the maintainer's to keep or clean.

## Analysis

At `47b4f5ec`:

```yaml
target directory, in the repository: none set
  core/.cargo/config.toml: wasm rustflags and CFLAGS only; no [build]
  doc/toolbox.md: no row names CARGO_TARGET_DIR; every core row builds
    into core/target of the checkout it runs in
  core/CLAUDE.md, Commands: the three gate lines, cd core first
target directory, outside it:
  the lead's memory note, "Cargo targets, disk and bindings": two built
    targets lent with CARGO_TARGET_DIR; touch every .rs under
    core/crates and core/bindings before every build; "a panic naming a
    removed .claude/worktrees/agent-* path is the sign"
  about 40 archived plans and results carry a CARGO_TARGET_DIR line
machine, 2026-10-09:
  disk: 913 GB, 25 GB free
  agent2/core/target 90 GB (debug/deps 66 GB, debug/incremental 17 GB)
  keepclone/core/target 85 GB; agent1 2.4 GB; agent3 1.7 GB (not built)
tests that compile a checkout path in, env!("CARGO_MANIFEST_DIR"):
  core/crates/keepclone-crypto/tests/support/mod.rs:12 (vectors)
  core/crates/keepclone-core/tests/golden_path.rs:118 (fixture)
  core/crates/keepclone-core/tests/facade.rs:20, tests/primitives.rs:15
the release library for tool/measure:
  doc/toolbox.md:759-762: `cargo build --release -p keepclone-flutter`
    and the same with `--examples`, two lines
  doc/toolbox.md:765-787: the second device's row, one line, --examples
  mobile/tool/measure/core_bridge_test.dart:32: the doc comment shows
    only the --examples line before KEEPCLONE_CORE_LIB=…/release/…so
  mobile/tool/measure/support/measure.dart:22, :219: comment and
    failure message name the --examples line
  core/bindings/flutter/Cargo.toml: crate-type cdylib, staticlib, rlib
```

**The mechanism, as `F125` found it.** A workspace crate's artifact name
carries a hash of its place in the workspace, the same in every
checkout. Cargo calls an artifact fresh when no source it read is newer
than the build. So a build from checkout A, made after checkout B's
files were last written, is fresh for B. `F125` saw it three ways: a
crate compiled against another checkout's `keepclone-sync`; 17 vector
tests panicking on a file under the other checkout; and a test count
six higher than the tree held. The executor confirms the first two
sentences against the pinned toolchain before writing them (claim C1).

**`B137`'s stale library.** `--examples` alone left
`core/target/release/libkeepclone_flutter.so` from eleven days earlier,
and frb's decoder panicked on it. Whether `--lib --examples` (or
another spelling) writes both in one line is for the executor to show
(claim C4).

## Implementation Strategy

Words in two files, plus the one-line fold-in of row 4.

1. In `doc/toolbox.md`, at the top of the core's rows, a heading that
   states the claim ("A cargo target serves one checkout", or close),
   a `trap:` block binding `core/.cargo/config.toml`, then, in a few
   sentences: why a borrowed target serves another checkout's code (the
   two facts of the mechanism, and the `CARGO_MANIFEST_DIR` symptom a
   reader will recognise); how to build another commit without a cold
   target (switch a checkout that has one); and that a target moved
   into another checkout needs one forced rebuild first. Name no
   machine path and no version.
2. The `cargo test` row gets one sentence pointing to it (a test run is
   where it bit); `core/CLAUDE.md`'s Commands section gets one line.
3. Row 4: the `tool/measure` row's release lines become one, the second
   device's row says the same line also writes the library, and the two
   Dart files' comments and message follow.

Rejected on the way:

- **A `[build] target-dir` in `core/.cargo/config.toml`**: it is how a
  target gets shared, not how one is kept.
- **A guard in `cairn guard bash` refusing `CARGO_TARGET_DIR` outside the
  checkout**: cairn's repository, and a rule for every project cairn
  serves; worth weighing only if H1's A is taken and the practice
  comes back.
- **A test that compares the compiled-in `CARGO_MANIFEST_DIR` with the
  run's**: it catches a stale test binary but not a stale library it
  links, so it would pass on `F125`'s first symptom.
- **Touching sources in a script**: the workaround the goal removes.

## Claims the checks must prove

The executor picks how. Each must be able to fail.

| # | Claim |
| --- | --- |
| C1 | With two checkouts sharing a target, a run in one can use the other's compiled workspace code, and cargo reports nothing: the trap as the toolbox will state it is real on the pinned toolchain |
| C2 | One checkout with its own target, switched by git between two commits that differ in a workspace crate, runs each commit's code with no touch and no `CARGO_TARGET_DIR` |
| C3 | A target moved into another checkout serves stale code until the one forced rebuild the doc names, and that rebuild is enough |
| C4 | The single release line of the `tool/measure` row leaves both `target/release/libkeepclone_flutter.so` and the second device rebuilt after a change under `core/`, where `--examples` alone does not rebuild the library |
| C5 | The trap block is read by `cairn context core/.cargo/config.toml` and passes `cairn arch check` |

## Files to Modify

```yaml
doc/toolbox.md:
  the trap heading at the top of the core rows (veto 2, 3); one
  sentence in the `cargo test` row; the `tool/measure` row's release
  lines and the second device's row (veto 4)
core/CLAUDE.md:
  Commands: one line pointing at the toolbox's trap
mobile/tool/measure/support/measure.dart:
  the _secondDevice comment and the failure message at :219 (veto 4)
mobile/tool/measure/core_bridge_test.dart:
  the doc comment's build line (veto 4)
```

No other file in the repository.

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a log
   line.
2. Show C1, C2 and C3 in scratch worktrees with a scratch target; keep
   what each run printed for the result.
3. Show C4, then settle the one release line.
4. Write the trap heading and the pointers (veto 2, 3).
5. Make the row-4 edits.
6. Run the product checks; `cairn context` and `cairn arch check` (C5).
7. Remove the scratch worktrees (`git worktree remove`) and the scratch
   target; `df -h /` before and after.
8. In the result: the replacement text for the lead's memory note's
   "Cargo targets" lines under H1's A (veto 7).

## Boundaries

- **No build setting changes.** Not `core/.cargo/config.toml`,
  `core/Cargo.toml`, a crate's `Cargo.toml`, `core/rust-toolchain.toml`
  or any profile; no `.rs` file. The trap binds `config.toml`; it does
  not edit it.
- **The lent targets are not touched.** No build, clean, move or
  `CARGO_TARGET_DIR` pointing at `agent2/core/target` or
  `keepclone/core/target`; disk cleanup is the lead's under H1.
- **Outside the repository stays as it is**: the lead's memory note,
  cairn's skills and guard. The executor proposes, the lead applies.
- **Rows not touched**: the `cargo ndk` rows (veto 5), the debug-build
  row's stale-library paragraph and `mobile/tool/golden_path_check.py`
  (`T114`), "Driving the emulator by hand" (`D048`, `D039`), the
  keystroke rows (`T085`).
- **The Dart edits are comments and one message string.** No path, no
  environment variable and no control flow in `measure.dart` changes.
- **No machine versions in docs**: no NDK, Rust or Flutter version and
  no `/home/...` path; name the file that pins it.
- No ADR, no message, no binding, no migration.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```sh
cd mobile && fvm dart format --output=none --set-exit-if-changed .
cd mobile && fvm flutter analyze
cairn arch check
cairn context core/.cargo/config.toml
```

No core gate: no Rust file changes. `fvm flutter test tool/measure` is
not required for a comment and a message string.

Assumptions about the tree at `47b4f5ec`, checked before the first edit:

- No tracked file outside `frontend/` sets `CARGO_TARGET_DIR` or a
  `target-dir`; `core/.cargo/config.toml` has no `[build]` table.
- `doc/toolbox.md` holds no `trap:` block today; the core rows start at
  the `cargo fmt --check` row (line 88).
- The `tool/measure` row's release lines are at `doc/toolbox.md:759-762`
  and the second device's row at `765`; `measure.dart:22` and `:219` and
  `core_bridge_test.dart:32` name the `--examples` line, and nothing
  else in `mobile/` or `core/` does.
- Nothing links to the second device row's anchor, so its heading may
  change.
- The pinned toolchain is installed (`rustup toolchain list`).
- No in-flight plan (`B149`, `F153`, `B164`, `B166`, `T085`) edits the
  rows or files above.

## Risks

- **A reproduction poisons a target.** Building checkout A into a
  target B uses leaves B's next build stale; that is C1. Shown by: the
  scratch target being the only one built into, and removed after.
- **Disk.** 25 GB free. A scratch target for `keepclone-crypto` is small;
  a release build of `keepclone-flutter` for C4 is several GB. Shown
  by `df -h /` before and after; prove C4 on the smallest crate that
  has a `cdylib` and an example if room is short.
- **The mechanism differs on the pinned toolchain** (C1 fails to
  reproduce). Then the doc states what was seen, and the log says so.
- **H1 answered B or C.** The trap paragraph's advice changes (B), or
  the task is re-planned as core work (C).

## Shared with other tasks

| Task | Status | Shared |
| --- | --- | --- |
| `B149` | review | No file. Its Tests borrowed `agent2`'s target with touches, the practice H1 replaces; nothing to rebase |
| `F153` | ready | No file. Plans core gates and an emulator run on the target the lead gives; its plan names none, so H1 changes its brief, not its plan |
| `B164` | ready | No file. Same as `F153` (core gates, emulator run) |
| `B166` | ready | No file. Same, core gates; its emulator run is optional |
| `D048` | backlog | `doc/toolbox.md`, "Driving the emulator by hand", another section; whichever lands second rebases |
| `T085` | ready | `doc/toolbox.md`, the keystroke rows; no line in common |
| `T114` | backlog | Neighbour: the packed library in `jniLibs/`, per checkout, never rebuilt by Gradle. This task does not make a stale `jniLibs/` show |

**Device.** None. Every claim is shown on the host, and the host can
run them idle.
