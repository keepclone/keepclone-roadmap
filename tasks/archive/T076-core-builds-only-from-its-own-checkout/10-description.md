# Keep a core build from using another checkout's compiled code

# Abstract

Several checkouts of this repository built the Rust core into one
shared build directory, and a build in one picked up code compiled in
another. A test run then passed or failed on code that was not in the
tree being tested. The practice behind it has changed (RFC009), but
nothing in the repository says why a borrowed build directory lies, so
the next person who shares one walks into the same trap.

# Context

- `F125`'s `50-result.md`, Tests: "The shared target served another
  checkout's artifacts more than once"; the numbers were taken only
  after touching every `.rs` file. Its `40-log.md` says how: twice
  `keepclone-core` compiled against a `keepclone-sync` built from
  another checkout, and once 17 crypto vector tests panicked on a
  vector file under the other checkout's path.
- Plans named a target by hand (`B092`, `B149`, `F125`: about 40
  archived tasks set `CARGO_TARGET_DIR`) and touched the edited sources
  first. No open task's plan does so any more.

**Where the sharing came from.** Nothing in this repository sets a
target directory: `core/.cargo/config.toml` has no `[build]` table and
no row of `doc/toolbox.md` names `CARGO_TARGET_DIR`. Each checkout's
documented commands build into its own `core/target`. The sharing was
the lead's practice: two built targets lent to agents in fresh
worktrees through `CARGO_TARGET_DIR`, and every `.rs` file touched
before each build. The two lent targets had grown to 90 GB and 85 GB.

**Why a borrowed target serves stale code.** A workspace crate's
artifacts carry the same name in every checkout, because cargo keys a
path crate by its place in the workspace, not by the checkout. Cargo
calls an artifact fresh when the sources are older than the build. So
an artifact another checkout built after this one's files were last
written is taken as this checkout's. A path compiled in with
`env!("CARGO_MANIFEST_DIR")` (the crypto vectors, the golden path
fixture) then points into the other checkout.

**Decided: who builds the core where** (RFC009, option A2, accepted by
the maintainer on 2026-10-09). A target is used only from the checkout
it sits in. An agent that builds the core works in a checkout that
owns a built target, switched by git to its commit; no
`CARGO_TARGET_DIR`, no touching. Which checkouts those are, and the
size at which one is cleaned (50 GB), are the lead's working notes,
outside the repository; the lead has applied them, and the one-time
cleanup is done (188 GB free on 2026-10-09). What is left for this
task is the repository's half: say why, and how to build another
commit without a cold target.

**Two neighbouring findings.**

- `B137`'s result: the `tool/measure` row lists
  `cargo build --release -p keepclone-flutter` and the same with
  `--examples` as two lines. Running only the second leaves the
  library from an earlier build, and frb's decoder panicked on it.
  Same symptom (a check runs on code not in the tree), one line in a
  row this task's page holds: folded in.
- `T100`'s and `B149`'s logs: `ANDROID_NDK_HOME` is unset in an agent's
  shell, and the `cargo ndk` row assumes it. Not this task: nothing
  stale is built, and finding the NDK's version without writing it
  down is a question of its own (plan, veto row 6).

# Goal

A core build and test run in one checkout only uses what that checkout
compiled, and the repository says why.

# Acceptance Criteria

- `doc/toolbox.md` says a cargo target serves one checkout, why a
  borrowed one serves another checkout's code, and how to build another
  commit without a cold target; `core/CLAUDE.md` points there. What it
  says matches what cargo does on the pinned toolchain.
- `doc/toolbox.md` has a row for emptying a target, saying why a target
  only grows and what emptying it costs.
- No row of `doc/toolbox.md` or line of `core/CLAUDE.md` asks a reader
  to name a target directory or touch sources to get a correct build.
- The `tool/measure` row's release build relinks the library as well
  as building the second device.

# Evidence

- `F125`'s `50-result.md` and `40-log.md`
- `B092`'s `30-plan.md`, Definition of done
- `B149`'s `50-result.md`, Tests ("All with `CARGO_TARGET_DIR=…`,
  sources touched before each build")
- `B137`'s `40-log.md` (the release `.so` from 2026-09-27) and
  `50-result.md`, Follow-up
- RFC009 (`roady rfc show RFC009`), its reviews and the maintainer's
  answer
- `df -h /` and `du -sh */core/target` on 2026-10-09, before and after
  the lead's cleanup
