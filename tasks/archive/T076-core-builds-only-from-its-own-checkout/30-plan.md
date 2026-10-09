# T076 plan

## Open to veto

Prepared under a lead at `47b4f5ec`, re-checked against main at
`378ec21f` after RFC009 was answered (option A2), with no maintainer in
the session. Each row is the default taken; the task follows it unless
the maintainer says otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | The repository's change is words: a trap section and a `cargo clean` row in `doc/toolbox.md`, one line in `core/CLAUDE.md`, and the row-5 fold-in. No cargo config, profile, script or Rust change | Nothing in the repository shares a target; the sharing was a practice outside it, and RFC009 changed the practice. What the repository lacks is the reason, so the next person does not share one again | A guard or tripwire that makes a borrowed target fail (Implementation Strategy, rejected shapes) |
| 2 | The claim sits once, as a heading with a `trap:` block, at the top of the core's rows in "Is the code still good?" (before `cargo fmt --check`), binding `core/.cargo/config.toml`; the `cargo test` row and `core/CLAUDE.md` point to it | `config.toml` is where a shared `build.target-dir` would be written, so `cairn context` shows the trap to whoever is about to write it; the toolbox is the page that says where a build lands. `doc/` is a scanned root | A new page `core/doc/architecture/building.md`, indexed from `core/doc/architecture.md` |
| 3 | The doc gives one way to build another commit without a cold target: switch the checkout that owns a built target to it (`git switch -c <branch> <sha>` to work on it, `git switch --detach <sha>` to read it). It says nothing about moving a target | git rewrites the files that differ, and their new times are what cargo's freshness check reads. A moved target is a borrowed one, which the trap already covers; A2 moves none | A sentence that a moved target needs one forced rebuild first, with a claim to prove it |
| 4 | A row `cd core && cargo clean`, right after the trap section: a target keeps every build cargo made, so each change to `Cargo.lock`, the toolchain or a profile adds one beside the old; emptying it costs one cold build. It names no size | The lead's practice now runs `cargo clean`, and a toolchain command without a toolbox row is not shipped. A target that only grows is a surprise to anyone, not only to a lead. The 50 GB line is about this machine and lives in the lead's notes, one place to change it | No row (RFC009 named only the trap and the `core/CLAUDE.md` line); or the row with the 50 GB line in it |
| 5 | Fold in `B137`'s finding: the `tool/measure` row's two release lines become one build that writes both the library and the second device; the second device's own row, `measure.dart`'s comment and failure message and `core_bridge_test.dart`'s comment say the same | The same symptom (a check run on code the tree did not just compile), one line in a row this task's page holds, and the test's own comment shows the line that left the library stale | Leave it to a toolbox batch, or to `T114` |
| 6 | `ANDROID_NDK_HOME` unset in an agent's shell (`T100`, `B149`) is not folded in | Nothing stale is built; the fix needs a way to read `flutter.ndkVersion` from Flutter's pin without writing the version into a doc, which is a question of its own | A line in the `cargo ndk` row giving that command |
| 7 | Lead's decision 2026-10-09, not reviewed. T076's executor and reviewer take no slot. They build only in scratch checkouts under the agent's own worktree, each with its own target under that checkout; for C1 a second scratch checkout borrows the first's scratch target, which is the claim. Debug for C1, C2 and C4; release only for C3. Everything scratch is removed before the hand-back. All scratch targets together stay under 60 GB. The agent reports the disk freed. Evidence on the host, no device | RFC009's rule keeps agents' routine core builds out of the maintainer's checkout and bounds the slots' targets; a demonstration in a scratch checkout with its own scratch target, removed before hand-back, breaks neither. C1 must never run in a slot's target: it would leave that target serving scratch code to the next agent | The lead gives the executor a slot for C2 and C4, and C1 and C3 alone run in scratch |
| 8 | The lead's working notes are not read or edited by the executor. They already carry A2 and the 50 GB line; the lead compares them with the new toolbox text at the accept | The notes are the lead's and outside the repository and the store | The result carries a replacement for the notes' lines |
| 9 | No ADR and no ADR edit. `ADR-0010` (toolchains pinned in the repository) is untouched: no pin moves | Where a build lands on one machine is a working practice, not a decision about the system (RFC009's engineering review) | An ADR "a cargo target serves one checkout" |
| 10 | `components` stays `meta`; the two Dart files of row 5 change comments and one failure message only | No Dart behaviour changes | Add `mobile` |
| 11 | Executor: the single release line is `cargo build --release -p keepclone-flutter --lib --examples`, and the `cargo clean` row names a toolchain change beside a profile and `Cargo.lock`, each shown in C4 | `--lib` is the smallest flag that makes cargo write `target/release/libkeepclone_flutter.so` (C3); the toolchain case cost one small build to show | `--all-targets`, which also builds tests and benches; a row naming only what the plan named |
| 12 | Executor: the `core/CLAUDE.md` pointer sits under the three gate lines, as a short paragraph naming the toolbox heading | Those lines are what builds into the target | A line in the Layout section |

## Analysis

At `378ec21f` (main; `doc/toolbox.md`, `core/CLAUDE.md`,
`core/.cargo/config.toml` and the two Dart files are unchanged since
`47b4f5ec`):

```yaml
target directory, in the repository: none set
  core/.cargo/config.toml: wasm rustflags and an [env] CFLAGS line; no
    [build]; cairn context lists two wasm traps on it, from
    core/doc/architecture/storage.md
  doc/toolbox.md: no row names CARGO_TARGET_DIR or cargo clean; no
    trap: block; every core row builds into core/target of the checkout
    it runs in; the core rows start at the cargo fmt row (line 88)
  core/CLAUDE.md, Commands: the three gate lines, cd core first
target directory, outside it (RFC009, A2, applied by the lead):
  core agents build only in checkouts that own their target, switched
    by git; no CARGO_TARGET_DIR, no touch
  a checkout's target is cleaned before an agent starts in it if it is
    over 50 GB
  open task plans: none sets CARGO_TARGET_DIR; about 40 archived ones do
machine, 2026-10-09, after the lead's one-time cleanup:
  disk: 913 GB, 188 GB free
  targets: 1.2 to 7.8 GB per checkout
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
  mobile/tool/measure/support/measure.dart:22, :218-219: comment and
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
six higher than the tree held. RFC009's engineering review read the same
from cargo's fingerprinting, without a build. The executor confirms it
on the pinned toolchain before writing it (claim C1).

**Why a target only grows.** cargo never deletes an output it built. A
`Cargo.lock` update, a toolchain bump or a profile change writes a new
set beside the old; one lent target held 56 distinct `keepclone_core`
builds (RFC009). Claim C4.

**`B137`'s stale library.** `--examples` alone left
`core/target/release/libkeepclone_flutter.so` from eleven days earlier,
and frb's decoder panicked on it. Whether `--lib --examples` (or
another spelling) writes both in one line is for the executor to show
(claim C3).

## Implementation Strategy

Words in two files, plus the one-line fold-in of row 5.

1. In `doc/toolbox.md`, at the top of the core's rows, a heading that
   states the claim ("A cargo target serves one checkout", or close),
   a `trap:` block binding `core/.cargo/config.toml`, then, in a few
   sentences: why a borrowed target serves another checkout's code (the
   two facts of the mechanism, and the `CARGO_MANIFEST_DIR` symptom a
   reader will recognise); and how to build another commit without a
   cold target (switch the checkout that owns one, veto row 3).
2. Right after it, the `cd core && cargo clean` row (veto row 4).
3. The `cargo test` row gets one sentence pointing to the trap (a test
   run is where it bit); `core/CLAUDE.md`'s Commands section gets one
   line.
4. Row 5: the `tool/measure` row's release lines become one, the second
   device's row says the same line also writes the library, and the two
   Dart files' comments and message follow.

Rejected on the way:

- **A `[build] target-dir` in `core/.cargo/config.toml`**: it is how a
  target gets shared, not how one is kept.
- **A guard in `cairn guard bash` refusing `CARGO_TARGET_DIR` outside the
  checkout**: cairn's repository, and a rule for every project cairn
  serves; worth weighing only if lending comes back.
- **A test that compares the compiled-in `CARGO_MANIFEST_DIR` with the
  run's**: it catches a stale test binary but not a stale library it
  links, so it would pass on `F125`'s first symptom.
- **Touching sources in a script**: the workaround the goal removes.
- **A rebuild-on-checkout variable read in every crate** (RFC009's
  option C): not chosen.

## Claims the checks must prove

The executor picks how. Each must be able to fail.

| # | Claim |
| --- | --- |
| C1 | With two checkouts sharing a target, a run in one can use the other's compiled workspace code, and cargo reports nothing: the trap as the toolbox will state it is real on the pinned toolchain |
| C2 | One checkout with its own target, switched by git between two commits that differ in a workspace crate, runs each commit's code with no touch and no `CARGO_TARGET_DIR` |
| C3 | The single release line of the `tool/measure` row leaves both `target/release/libkeepclone_flutter.so` and the second device rebuilt after a change under `core/`, where `--examples` alone does not rebuild the library |
| C4 | After a change to a build input (a profile setting or a dependency), a target holds the old build's artifacts beside the new; `cargo clean` empties it |
| C5 | The trap block is read by `cairn context core/.cargo/config.toml` and passes `cairn arch check` |

## Files to Modify

```yaml
doc/toolbox.md:
  the trap heading at the top of the core rows (veto 2, 3); the
  `cargo clean` row after it (veto 4); one sentence in the `cargo test`
  row; the `tool/measure` row's release lines and the second device's
  row (veto 5)
core/CLAUDE.md:
  Commands: one line pointing at the toolbox's trap
mobile/tool/measure/support/measure.dart:
  the _secondDevice comment and the failure message at :218-219 (veto 5)
mobile/tool/measure/core_bridge_test.dart:
  the doc comment's build line (veto 5)
```

No other file in the repository.

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a log
   line.
2. Show C1, C2 and C4 in scratch checkouts with a scratch target; keep
   what each run printed for the result.
3. Show C3, then settle the one release line.
4. Write the trap heading, the `cargo clean` row and the pointers
   (veto 2, 3, 4).
5. Make the row-5 edits.
6. Run the product checks; `cairn context` and `cairn arch check` (C5).
7. Remove the scratch checkouts (`git worktree remove`) and their
   targets before the hand-back; `df -h /` before and after, and the
   disk freed in the result (veto 7).

## Boundaries

- **No build setting changes.** Not `core/.cargo/config.toml`,
  `core/Cargo.toml`, a crate's `Cargo.toml`, `core/rust-toolchain.toml`
  or any profile; no `.rs` file. The trap binds `config.toml`; it does
  not edit it. C4's input change happens in a scratch checkout only.
- **No target but the scratch ones is touched.** No build, clean or
  `CARGO_TARGET_DIR` pointing at `agent2/core/target`,
  `agent3/core/target` or the maintainer's checkout's target. Cleaning
  those is the lead's.
- **The repository's words name no checkout and no machine.** "The
  checkout that owns the target", never "slot"; no `agent2`, `agent3`
  or `/home/...` path; no disk size of this machine and no 50 GB line
  (veto 4); no NDK, Rust or Flutter version (name the file that pins
  it).
- **Outside the repository stays as it is**: the lead's notes, cairn's
  skills and guard.
- **Rows not touched**: the `cargo ndk` rows (veto 6), the debug-build
  row's stale-library paragraph and `mobile/tool/golden_path_check.py`
  (`T114`), "Driving the emulator by hand" (`D048`), the keystroke rows
  (`T085`).
- **The Dart edits are comments and one message string.** No path, no
  environment variable and no control flow in `measure.dart` changes.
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

Assumptions about the tree at `378ec21f`, checked before the first edit:

- No tracked file outside `frontend/` sets `CARGO_TARGET_DIR` or a
  `target-dir`; `core/.cargo/config.toml` has no `[build]` table.
- `doc/toolbox.md` holds no `trap:` block and no `cargo clean` row
  today; the core rows start at the `cargo fmt --check` row (line 88).
- The `tool/measure` row's release lines are at `doc/toolbox.md:759-762`
  and the second device's row at `765`; `measure.dart:22` and `:219` and
  `core_bridge_test.dart:32` name the `--examples` line, and nothing
  else in `mobile/` or `core/` does.
- Nothing links to the second device row's anchor, so its heading may
  change.
- The pinned toolchain is installed (`rustup toolchain list`).
- No in-flight plan (`F153`, `B164`, `B166`, `T085`) edits the rows or
  files above.

## Risks

- **A reproduction poisons a target.** Building checkout A into a
  target B uses leaves B's next build stale; that is C1. Shown by: the
  scratch target being the only one built into, and removed after.
- **Disk and time.** 188 GB free. A scratch target for
  `keepclone-crypto` is small; a cold release build of
  `keepclone-flutter` for C3 is several GB and about twenty minutes.
  Shown by `df -h /` before and after.
- **The mechanism differs on the pinned toolchain** (C1 fails to
  reproduce). Then the doc states what was seen, and the log says so.

## Noticed

- `ANDROID_NDK_HOME` is unset in an agent's shell, and the toolbox's
  `cargo ndk` rows assume it (`T100`, `B149`); not this task (veto 6).

## Shared with other tasks

| Task | Status | Shared |
| --- | --- | --- |
| `F153` | in-progress | No file. Core gates in the checkout the lead gives |
| `B164` | review | No file. Same as `F153` |
| `B166` | ready | No file. Same, core gates; its emulator run is optional |
| `T085` | ready | `doc/toolbox.md`, the keystroke rows; no line in common |
| `D048` | backlog | `doc/toolbox.md`, "Driving the emulator by hand", another section; whichever lands second rebases |
| `T114` | backlog | Neighbour: the packed library in `jniLibs/`, per checkout, never rebuilt by Gradle. This task does not make a stale `jniLibs/` show |

**Device.** None. Every claim is shown on the host, and the host can
run them idle.
