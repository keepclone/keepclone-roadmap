# Give the device checks' commands toolbox entries an agent can run

# Abstract

The device walk at the end of a task builds a debug app, and a phone
measurement runs a test program built for the phone over `adb`, but the
toolbox page lists neither, so the guard that allows only listed
commands has nothing to allow, and each batch rebuilds the steps from
the last task that ran them. The entry for regenerating the bindings
checked its result with a `git` command the guard refuses from an
agent's worktree; it was respelled on 2026-10-03 and has not been run
from a worktree since.

# Context

Found in `B102`'s execution, 2026-09-24; the second half was hit by
three executors before it (see Evidence).

```yaml
doc/toolbox.md, at 0cddf6b:
  816-845 '### cd mobile && fvm flutter build apk --release':
    the only APK row. "The release build is the one that proves
    anything: a debug core library is ten times slower and nineteen
    times larger, and the debug manifest declares permissions the
    release one does not." --target-platform is required (an
    armeabi-v7a slice otherwise ships with no core library)
  no row builds with --debug
  520-538 '### cd mobile/packages/keepclone_core &&
    flutter_rust_bridge_codegen generate':
      ... && git -C ../../.. status --porcelain core/bindings/flutter \
           mobile/packages | grep -v '^??' | wc -l   # 0 when nothing moved
the device protocol (the lead's, not in the repository):
  cargo ndk (toolbox row 772) then
  cd mobile && fvm flutter build apk --debug \
    --target-platform android-arm64,android-x64
CLAUDE.md: "A toolchain command without a row there is not shipped",
  and the PreToolUse guard refuses a Bash call that runs the toolchain
  any other way (cairn's doc/reference/guard.md)
```

The two halves are one page and one kind of fix, so they are one
task. The debug row is not free: the release row argues that only a
release build proves anything, and a debug row next to it has to say
what a debug build is for (a walk that checks behaviour, not size or
speed or the manifest) or it contradicts its neighbour.

Decided (preparation, 2026-10-07, open to the lead's veto):

- The debug APK is the walk's build by decision, not by habit:
  `mobile/tool/golden_path_check.py` builds `--debug` itself because
  `run-as` reads an app's files only when it is debuggable, and the
  golden path row says so. A debug APK packs the same release core
  library `cargo ndk` wrote into `jniLibs/`; what is debug in it is the
  Dart and the manifest. The new row says that, so it agrees with the
  release row rather than contradicting it.
- The `git -C ../../..` spelling is gone: `512afc10` (2026-10-03)
  replaced it with an `md5sum` of the generated files from the
  repository root, before and after a second run. What is left of
  that half is one run from an agent's worktree.

## Widened, 2026-10-07: the library the debug APK packs

Found in `B148`'s execution (its `40-log.md`, "The device library",
and `task-execute-B148` in the friction inbox). `jniLibs/` is ignored
by `mobile/.gitignore`, so each checkout has its own copy or none.
The main checkout's was from 2026-09-22, older than the bindings
(last changed 2026-09-27); an APK packing it stops at launch on the
content hash. The executor found that by reading the hash out of each
`.so`, and packed a matching x86_64 library from a checkout's
`core/target/` by hand. With no debug row, it built the release row
instead. The debug row has to say that the library is per checkout
and comes from the `cargo ndk` row, and how a stale one shows.

## Widened, 2026-09-27: the measurement cross-built for a phone

Found in `T090`'s preparation, 2026-09-27 (its plan, Open to veto row
7: "the cross-built test binary has no toolbox row"). The device steps
run a third toolchain product the page does not list:
`keystroke_over_a_session`, `T094`'s measurement, built as an arm64
test binary and run over `adb`.

```yaml
doc/toolbox.md, at ff4cfbc8:
  212-266 '### cd core && cargo test --release -p keepclone-core
    --test keystroke_over_a_session ...': the host run only
  693-717 the cargo ndk row: builds the binding's library, not a test
    binary
the device steps, as run on the phone batch at dcb097b (T094's route
  test_binary_over_adb):
  the binary cross-built for aarch64-linux-android (release), then
  adb push .../t094-keystroke_over_a_session-dcb097b-arm64 \
    /data/local/tmp/t094
  adb shell chmod 755 /data/local/tmp/t094
  adb shell env TMPDIR=/data/local/tmp /data/local/tmp/t094 \
    what_a_view_costs_at_scale --ignored --exact --nocapture \
    --test-threads=1
  five runs, one after another; then the tidy-up
  adb shell rm -r /data/local/tmp/t094 \
    /data/local/tmp/keystroke-over-a-session-*
after T090: the by-hand `rm` of keystroke-over-a-session-* is no
  longer needed (T090's result); the binary's own `rm` still is
```

It is the same kind of gap as the debug APK: a command the device work
runs with no spelling in the toolbox, so each batch rebuilds it from
the last page that ran it. It is `T094`'s kind of measurement, and a
later one (a phone rerun of `T092`'s or `T093`'s figures) takes the
same route. The build line itself is not recorded anywhere in the
repository; the row has to be written from a run.

# Goal

Every command the device walk, the bindings check and a measurement
run on a phone use has a row in the toolbox, in a spelling the guards
accept from an agent's worktree.

# Acceptance Criteria

- Either `doc/toolbox.md` has a row for the debug APK build, with
  `--target-platform`, saying what it is for and what it does not
  prove, or the task records that the walk uses the release row and
  the protocol's owner is told.
- The bindings row's done check is spelled so that it runs from an
  agent's worktree without the guard refusing it; run once there to
  show it.
- The debug row says that `jniLibs/` is per checkout and is filled by
  the `cargo ndk` row, and how a library older than the bindings
  shows on the device.
- `doc/toolbox.md` has a row (or a paragraph in the
  `keystroke_over_a_session` row) for building that test binary for
  arm64 and running it on a phone over `adb`, with `TMPDIR` set. It is
  run once on the emulator, built for x86_64 by the same spelling, to
  show the spelling works and what it leaves on the device; the arm64
  build is made, and its run on a phone is left as a phone step.
- No other row changes.

# Evidence

- Source: `B102`'s execution, 2026-09-24 (its `50-result.md`,
  Findings to file: "`doc/toolbox.md` has no row for a debug APK
  build, which the device protocol builds").
- Friction reports naming the `git -C ../../..` refusal:
  `task-execute-B102`, `task-execute-B107`, and earlier
  `task-execute-B088`, `task-execute-F125`, `task-execute-F110`,
  `task-execute-B081`, `task-execute-T068`, `review-B087`,
  `review-B076` (`cairn friction store`).
- `doc/toolbox.md:520-538, 772, 816-845` (at 0cddf6b)
- `T090`'s `30-plan.md`, Open to veto row 7, 2026-09-27
- `T094`'s device steps under *Widened*, as run on the phone batch at
  dcb097b (Galaxy S23, 2026-09-27); raw output of the
  five runs, `T094-phone.txt` and `T094-phone-run2.txt` to
  `T094-phone-run5.txt`, in `T094`'s `artifacts-dcb097b/`
- `doc/toolbox.md:212-266, 693-717` (at ff4cfbc8)
- `B148`'s `40-log.md`, "The device library", and the friction report
  `task-execute-B148`, 2026-10-07; `512afc10`, the bindings row's
  respelling, 2026-10-03
