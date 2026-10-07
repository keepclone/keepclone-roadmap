# Result — D021

## Commit

Committed under the lead's permission on
`doc/D021-toolbox-entries-for-device-checks`, `80e25787`, on main
`99862a2d`:

```text
doc(mobile): give the debug walk's build and a phone measurement rows

Device walks build a debug APK and phone measurements run a test
binary over adb, but the toolbox listed neither, so each batch rebuilt
the steps from the last task that ran them. The debug row says what the
build is for, that it packs the same release core from a per-checkout
jniLibs/, that the content hash misses some stale libraries, and that
an older APK cannot open a database a newer core migrated.

Closes D021
```

Steps the lead's brief took over: the branch (cut detached from
`1e4679be`, rebased onto `99862a2d` after review round 1), the commit,
and the status changes (no `roady task start`
or `roady task review` from here; the task stays `in-progress` for the
lead to move).

## Summary

Two new rows in `doc/toolbox.md`, each written from a run, and nothing
else changed (107 lines added, 0 removed):

- `cd core && cargo ndk -t arm64-v8a test --release -p keepclone-core
  --test keystroke_over_a_session --no-run`, after the keystroke row:
  build the measurement for a phone with `ANDROID_NDK_HOME` set to the
  NDK `flutter.ndkVersion` names, find the binary, push, run one
  measurement under `TMPDIR=/data/local/tmp`, remove it.
- `cd mobile && fvm flutter build apk --debug`, after the release row:
  what the walk's build is for and what it does not prove, the release
  core it packs, `jniLibs/` per checkout, how a stale library shows and
  when it does not, and that `install -r` does not go back to an older
  build.

## Acceptance Criteria

| Criterion | Evidence |
|---|---|
| Debug APK row with `--target-platform`, what it is for, what it does not prove | The new row; its build line ran as written: `✓ Built build/app/outputs/flutter-apk/app-debug.apk`, Gradle 198.4 s. On the base, `grep -n -- '--debug' doc/toolbox.md` finds only the emulator row's `flutter run` line |
| Bindings row's done check runs from an agent's worktree | Run from this worktree: generate (no change, `git status --porcelain` empty), `find … -exec md5sum {} +` (9 files), generate again, same line: `diff` of the two lists empty. No refusal. Row not edited (veto row 3) |
| Debug row: `jniLibs/` per checkout, filled by `cargo ndk`, how a stale one shows | The row's third and fourth paragraphs. This worktree had no `jniLibs/` before the `cargo ndk` row ran. The stale symptom is the emulator row's `content hash` line; the row also says the hash stood through `9b6f86b7`, so not every stale library shows |
| Test binary row: arm64 build, `adb`, `TMPDIR`; run once on the emulator as x86_64; arm64 built | x86_64: built, pushed, run: `test result: ok. 1 passed … finished in 72.37s`; `/data/local/tmp` held only the binary afterwards, and only what it held before once the `rm` line ran. arm64: built, `ELF 64-bit LSB pie executable, ARM aarch64`, sha256 `eeb3e0eb…b3a40f`; its phone run is under Device check |
| No other row changes | `git diff --numstat 99862a2d`: `107 0 doc/toolbox.md` |

## Changes

- `doc/toolbox.md`: the two rows above. No other file.

## Tests

```yaml
cargo ndk row (both ABIs, as written, with ANDROID_NDK_HOME and the
  brief's CARGO_TARGET_DIR): Finished twice, "Copying libraries to
  …/mobile/android/app/src/main/jniLibs"
debug row, every line, on emulator-5554:
  build:    ✓ Built app-debug.apk
  ls:       both libkeepclone_flutter.so, 04:58, written by the run above
  unzip:    arm64-v8a/ libVkLayer_khronos_validation.so, libdartjni.so,
            libflutter.so, libkeepclone_flutter.so; x86_64/ the last three
  install:  Success; the account and its notes kept (screenshot)
  am start: the notes list, DEBUG banner
  run-as:   files/keepclone.sqlite, -shm, -wal listed
  logcat:   no "content hash" line
  also:     aapt dump badging: application-debuggable; dump permissions:
            INTERNET and the receiver permission, as the release build
test binary row, x86_64 on emulator-5554: as above
bindings row: as above
cairn arch check: no findings
cairn context doc/toolbox.md: outside every registry, no record or
  trap binds it
pre-commit hook: no findings (three checks)
```

Every `cargo ndk` run had `ANDROID_NDK_HOME` set to the NDK
`flutter.ndkVersion` names, as both rows that run it now say. The runs
differ from the rows' text in one way: the build's target directory was `{keepclone}/agent2/core/target` (the
brief's), so the `ls -t` and push lines used that path for `target/`.

## Device check

The phone step left for the maintainer's next phone batch, with
`<serial>` the phone's: the test binary row as written, from `core/`,
with `what_a_view_costs_at_scale`. The arm64 binary built here was not
run.

The emulator: left signed in to the golden-path account with its
notes, network on, `adb reverse tcp:8080 tcp:8080` in place. It now
runs the debug build of `1e4679be`, not the release build it had: that
one cannot open the database once this build migrated it (`40-log.md`).
The original APK is at
`/tmp/claude-1000/{keepclone}-agent1/04353957-80fd-4c24-964b-4571e51b1577/scratchpad/D021-emulator-found.apk`.

## Documentation

Only the two rows. Left alone on purpose: the release row's sentence
that the debug manifest declares permissions the release one does not
(no longer true, see Follow-up), the emulator row (`D034`'s), the
by-hand section (`D037`'s), the bindings row.

## Follow-up

- **A stale core library can pass every check a device walk has.** The
  content hash stood through `9b6f86b7` (a field added to
  `Reply::Edited`), and `golden_path_check.py` checks only that a
  library exists. A walk on a library older than such a change runs
  with a Rust side that encodes `Reply::Edited` without the field the
  Dart side decodes. For the lead to file (developer-facing; it could
  make a device walk report a fault that is not in the code under
  test).
- **The release row says the debug manifest declares permissions the
  release one does not;** `aapt` shows the same permissions on both,
  since the app declares `INTERNET` in `src/main/`. A nit for whoever
  next edits that row.

friction: none
