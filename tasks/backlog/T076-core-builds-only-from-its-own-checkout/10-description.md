# Keep a core build from using another checkout's compiled code

# Abstract

Several checkouts of this repository build the Rust core into one shared
build directory, and a build in one has picked up code compiled in
another. A test run can then pass or fail on code that is not in the
tree being tested, which is why plans today name a build directory by
hand or touch sources to force a rebuild.

# Context

- `F125`'s `50-result.md`, Tests: "The shared target served another
  checkout's artifacts more than once"; the numbers were taken only
  after touching every `.rs` file. Its `40-log.md` says how: twice
  `keepclone-core` compiled against a `keepclone-sync` built from
  another checkout, and once 17 crypto vector tests panicked on a
  vector file under the other checkout's path.
- Ready plans name a target by hand (`B092`, `B149`, `F125`: about 40
  tasks in the archive set `CARGO_TARGET_DIR`) and touch the edited
  sources first.

**Where the sharing comes from.** Nothing in this repository sets a
target directory: `core/.cargo/config.toml` has no `[build]` table and
no row of `doc/toolbox.md` names `CARGO_TARGET_DIR`. Each checkout's
documented commands build into its own `core/target`. The sharing is
the lead's practice, kept in the lead's memory note ("Cargo targets"):
two built targets (`agent2/core/target` and the main checkout's), and an
agent in a fresh worktree points `CARGO_TARGET_DIR` at one, because a
target is about 20 GB and the disk is nearly full (25 GB free of 913 GB
on 2026-10-09; the two shared targets hold 90 GB and 85 GB). The same
note says to touch every `.rs` file before each build.

**Why a borrowed target serves stale code.** A workspace crate's
artifacts carry the same name in every checkout, because cargo keys a
path crate by its place in the workspace, not by the checkout. Cargo
calls an artifact fresh when the sources are older than the build. So
an artifact another checkout built after this one's files were last
written is taken as this checkout's. A path compiled in with
`env!("CARGO_MANIFEST_DIR")` (the crypto vectors, the golden path
fixture) then points into the other checkout.

**Two neighbouring findings.**

- `B137`'s result (not `T100`'s): the `tool/measure` row lists
  `cargo build --release -p keepclone-flutter` and the same with
  `--examples` as two lines. Running only the second leaves the
  library from an earlier build, and frb's decoder panicked on it.
  Same symptom (a check runs on code not in the tree), one line in a
  row this task's page holds: folded in.
- `T100`'s and `B149`'s logs: `ANDROID_NDK_HOME` is unset in an agent's
  shell, and the `cargo ndk` row assumes it. Not this task: nothing
  stale is built, and finding the NDK's version without writing it
  down is a question of its own (plan, veto row 5).

# Open questions

- Who builds where: the plan's "Held for the maintainer" H1. The plan
  is written for its recommendation (a target is used only from the
  checkout it sits in; an agent building the core works in a checkout
  that has one).

# Goal

A core build and test run in one checkout only uses what that checkout
compiled.

# Acceptance Criteria

- `doc/toolbox.md` says a cargo target serves one checkout, why a
  borrowed one serves another checkout's code, and how to build another
  commit without a cold target; `core/CLAUDE.md` points there. What it
  says matches what cargo does on the pinned toolchain.
- The way the project gives an agent a built target no longer borrows
  one: plans no longer need to name a target or touch sources to get a
  correct build.
- The `tool/measure` row's release build relinks the library as well
  as building the second device.

# Evidence

- `F125`'s `50-result.md` and `40-log.md`
- `B092`'s `30-plan.md`, Definition of done
- `B149`'s `50-result.md`, Tests ("All with `CARGO_TARGET_DIR=…`,
  sources touched before each build")
- `B137`'s `40-log.md` (the release `.so` from 2026-09-27) and
  `50-result.md`, Follow-up
- the lead's memory note, "Cargo targets, disk and bindings"
- `df -h /` and `du -sh */core/target` on 2026-10-09
