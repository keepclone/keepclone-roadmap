# Plan — D021

Prepared 2026-10-07 at main `484bc7cb`, under the v2.1 lead.

## Open to veto

| # | Default | Why | Alternative |
|---|---------|-----|-------------|
| 1 | Add a debug APK row; do not move device walks to the release row | `golden_path_check.py` builds `--debug` because `run-as` needs a debuggable app; the phone APKs are debug builds | Walks use the release row, and no step may read the app's files |
| 2 | The debug row says it packs the same release core library from `jniLibs/`; only the Dart and the manifest are debug | That is what Gradle does, and it keeps the row from contradicting the release row's "a debug core library is ten times slower" | Say nothing about speed, and let readers guess |
| 3 | The bindings row is not edited; one run of it from the executor's worktree is the evidence | `512afc10` already removed `git -C ../../..` | Respell it again (nothing found wrong with it) |
| 4 | The test binary gets its own row, right after the `keystroke_over_a_session` row | The criterion allows either; a row has a header an agent can find, and the keystroke row stays unchanged | A paragraph inside the keystroke row |
| 5 | The new row is proven on the emulator with `-t x86_64`; the arm64 binary is built but not run | The executor has no phone; `T094` ran the same test on the emulator (`T094-emulator-trial.txt`) | Wait for the maintainer's phone batch before review |
| 6 | No one-ABI spelling of `cargo ndk` for the emulator | It would change the `cargo ndk` row, which criterion 5 forbids | A sentence in the debug row: `-t x86_64` alone is enough for the emulator |

## Analysis

```yaml
doc/toolbox.md at 484bc7cb:
  255-309 keystroke_over_a_session row: the host run only
  478-518 bindings row: md5sum of the generated files, from the
          repository root, before and after a second generate
  750-774 cargo ndk row: writes jniLibs/; "stale until this is run"
  793-838 release APK row: the only APK row
  974-1019 emulator row (D034's), 1021-1051 by-hand facts (D037's)
mobile/tool/golden_path_check.py:535-575:
  fvm flutter build apk --debug --target-platform <one ABI>;
  installs app-debug.apk; refuses to build when jniLibs/<abi>/ has no
  library, but cannot see a stale one
mobile/.gitignore:53: /android/app/src/main/jniLibs/
mobile/android/app/build.gradle.kts: release is signed with the debug
  key, so a debug and a release APK install over each other with
  install -r and keep the app's data (B148's log)
the guard (cairn doc/reference/guard.md): refuses fvm outside mobile/
  and bare flutter or dart; adb and cargo are not its business. The
  lead's harness also refuses a value computed at runtime in front of
  cargo or git (friction device-check-e6a87a6)
```

## Implementation strategy

Two new rows in `doc/toolbox.md`, written from a run, and one run of
an existing row.

- **The debug APK row**, after the release row, header
  `cd mobile && fvm flutter build apk --debug`. It says: what it is for
  (a walk that checks behaviour or reads the app's files with
  `run-as`: the golden path, a task's device steps); what it does not
  prove (speed, size, the shipped manifest — the release row's); that
  it packs `jniLibs/` as the release build does; that `jniLibs/` is
  ignored and per checkout, so a new worktree has none and an old one
  may be stale; and how a stale one shows. The executor writes the
  stale symptom it can show (the emulator row's `content hash` logcat
  line is the known one) and nothing it did not see.
- **The test binary row**, after the keystroke row: build the test
  for an Android ABI with `cargo ndk … test --release … --no-run`,
  push the binary cargo names, run it under
  `env TMPDIR=/data/local/tmp` with the test name, `--ignored --exact
  --nocapture --test-threads=1`, and remove what it left. The row says
  which ABI is the phone's and which the emulator's, and what it leaves
  on the device. Every line runs as written from an agent's worktree:
  no `$(…)`, no `$VAR` and no glob in front of `cargo`.
- **The bindings row**: run it from the worktree as written; no edit.

## Files to modify

- `doc/toolbox.md` — the two new rows only.

## Task checklist

1. Check the assumptions below against the tree.
2. Run the `cargo ndk` row in the worktree (both ABIs, as written).
3. Run the new debug row once on `emulator-5554`: build, the `unzip`
   listing if the row carries one, install, launch. Record what it
   showed.
4. Build the test binary for `x86_64` and `arm64-v8a`; run the
   `x86_64` one on the emulator under the row's lines; record the
   files it leaves and that the tidy-up removes them.
5. Run the bindings row (generate, then the `md5sum` line before and
   after a second generate) from the worktree.
6. Write both rows from those runs; `cairn context doc/toolbox.md`.
7. The result: each run's command and output, and under
   "## Device check" the arm64 run as a phone step.

## Boundaries

- **Only two new rows.** No existing row's text changes: not the
  release row, not `cargo ndk`'s, not the keystroke row, not the
  bindings row (criterion 5).
- **Not D034's or D037's sections**: "The shell on the emulator,
  against the packed release library" is `D034`'s, and the offline
  bullet in "Driving the emulator by hand" is `D037`'s.
- `mobile/tool/golden_path_check.py` is not changed, though it cannot
  see a stale library: that is a finding to file, not this task.
- The emulator is shared. Leave it as the lead's brief says (its APK,
  its account, network on, `adb reverse` back). Never `pm clear`;
  `install -r` keeps the account.
- No NDK, Flutter or Android build-tools version written into the
  page: name where the project pins them, as the rows around do.
- No copy of a `.so` from another checkout's `core/target/` in the
  doc: it is the `T076` problem (another checkout's build), not a
  recipe.

## Definition of done

Checks the paths imply:

- the new debug row, run once (step 3); the new test binary row, run
  once on the emulator (step 4); the bindings row, run once (step 5)
- `cairn arch check`
- `cairn context doc/toolbox.md`

Assumptions about the tree, to check before the first edit:

- the bindings row's block holds no `git` call (`512afc10`)
- no row in `doc/toolbox.md` builds with `--debug` except inside the
  emulator row's `fvm flutter run` line
- `jniLibs/` is ignored by `mobile/.gitignore`
- `flutter_rust_bridge_codegen` and `cargo-ndk` are on the `PATH`

## Risks

- `ANDROID_NDK_HOME` may not be set in the executor's shell; then
  `cargo ndk` takes the highest NDK under the SDK, which the `cargo
  ndk` row warns about. A build that fails at link time is the sign.
- The binary path cargo prints carries a hash; a row that globs it may
  be refused. The run in step 4 is what shows the spelling passes.
- `cd core && cargo …` shares a target directory across checkouts
  (`T076`); a test binary from another checkout's build is the sign a
  run took the wrong one. Its file time against the build's is the
  check.
