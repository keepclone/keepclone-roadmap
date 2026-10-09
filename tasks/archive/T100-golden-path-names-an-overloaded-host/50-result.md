# Result — T100

Branch `chore/T100-golden-path-names-an-overloaded-host`, cut from
main's hash b1b0a395, tip **82fd15b7**: two commits, d78782a8 and
82fd15b7. Committed by the executor under the lead's permission.

## Commit

The second commit, after review round 1:

```text
chore(mobile): name a screen with no window, and which fields read back

Since the dump file is removed before each dump, three dumps that find
no window ended a run with adb's own words ("command adb pull ...
exited 1"). The run now fails saying there was no window to read,
quoting uiautomator, with the load beside it like the other causes.

The toolbox said every typed field is read back; the hashtag is not,
so it now names the server address, the title and the body.

Review round 1 of T100.
```

The first:

```text
chore(mobile): make the golden path say when a loaded host failed it

On a loaded host the emulator loses taps and keys, and the golden path
then failed with "the server never answered" or "the field would not
take", sending the reader after the server or the app. It typed the
server address without reading it back, so a mangled address read as a
dead server.

On an emulator the run now waits up to 3 minutes after its build for
the host's 1-minute load to fall to --max-load (8), and stops before
pm clear if it does not; on a phone it prints the load. Every failure
prints the load at that moment, names a starved emulator above the
threshold, and quotes the start screen's sentence or a system dialog.
The address goes through the typing helper, which waits for the field
to read focused and reads back what landed. A failed connection test
says what the field held and whether the server still answers the host.

A screen dump with no window to read wrote nothing and exited 0, so the
script read the previous dump as current; the file is now removed
before each dump.

Closes T100
```

## Steps the lead took over

- Cutting the branch (from main's hash, not by name).
- `roady task start` and `roady task review`: neither run here. The log
  and this file are left uncommitted in the store.
- The commit, given for the task branch.

## Summary

Three pieces inside `mobile/tool/golden_path_check.py`, as planned:

1. **Load, read and checked.** `os.getloadavg()`, printed before the
   first device step; checked after build and install, before
   `pm clear`. On an emulator (read from `ro.boot.qemu` /
   `ro.kernel.qemu`, not from the serial) above `--max-load` (default
   8) it waits up to 180 s, printing the load every 15 s, then stops
   with the load, the threshold, a `--max-load` value that would run,
   and that the app's data was not cleared. On a phone it prints the
   load and goes on.
2. **Failures that name the cause.** Every failure prints the load at
   that moment; on an emulator above the threshold, "likely cause: a
   starved emulator". From the last screen read it adds the start
   screen's sentence (the keystore named for the keystore's two),
   "still starting", or the text of a system dialog (package
   `android` only). A failed connection test adds what the address
   field read and whether `/server/info` still answers the host.
3. **Typing that reads back.** The address goes through
   `_type_into_field`, which now waits (at most 3 taps) for the field
   to read focused, clears what is not the field's empty reading,
   types, reads back, retries once, and names the field ("address
   field", "title", "body") when it fails. `[ok]` is printed only for
   what the field read back.

Folded in, both in the script:

- **A failed screen dump returned the previous screen.**
  `uiautomator dump` with no window writes nothing and exits 0, and
  the pull read the old file. Run D1 printed "connect screen is up"
  from the previous run's dump while the app was still starting. The
  file is now removed before each dump; the retry count is unchanged.
  When all three tries write no file, the run fails as "no window to
  read on the device", quoting uiautomator's own words, with the load
  beside it. Before review round 1 this case ended in adb's raw pull
  error.
- `main` did not catch the `ET.ParseError` that `dump_ui` re-raises,
  so that failure printed a traceback and no load. It is now reported
  like the others.

Where to look: `require_quiet_host`, `failure_context`,
`screen_causes`, `_connection_test_failed`, `_type_into_field` and
`_focus_field`, `dump_ui`, `main`.

## Acceptance Criteria

Outputs are in the scratchpad
`/tmp/claude-1000/{keepclone}-agent1/48355f8a-3b6e-4d49-935b-c5a81e780aca/scratchpad/`,
prefixed `T100-`. The probe (`T100-probe.py`, not committed) loads the
script by path and checks its pure parts. Its mutation run
(`T100-probe-mutant-out.txt`) used a copy with six behaviours removed
and turned 11 of 27 claims red, one or more per mutation. The base
script has none of these functions, so every claim fails there.

| Criterion | Evidence | What it showed |
|---|---|---|
| Load printed before the first device step | runs A-D2: `host load 1.1 (1-minute average)` is the line after the step heading, before `require_device` | holds; not printed on the base |
| Emulator above the threshold waits a bounded time, then stops before `pm clear`, saying load, threshold, flag | run A (`--max-load 0`, `T100-runA-maxload0.txt`): 12 `[wait]` lines over 180 s (loads 5.8-24.0), then "stayed above --max-load 0 for 3 min (now 9.0) ... stopped before `pm clear` ... pass --max-load 9". Afterwards `run-as ... ls -l files` showed `keepclone.sqlite` (1.5 MB) and the `profileInstalled` files from 2026-10-07, which `pm clear` would have deleted. Probe: the stop after `LOAD_WAIT_SECONDS`, the message parts | stops, bounded, data kept. Mutation: `load_stops_run` ignoring the device kind turns "phone at load 20 does not stop" red |
| A wait that ends below the threshold goes on | run D2 (`T100-runD2-full.txt`): waited from 18.9 through 8.6, `[ok] host load 6.7`, then a full pass. Probe: loads 12, 10, 7 go on after two waits | holds |
| On a phone the load is printed and does not stop | probe only (no phone run): phone at load 20 returns without waiting and prints "host load 20.0; a phone runs the app on its own CPU" | holds in the decision; no phone was attached |
| Every failure prints the load at that time; names a starved emulator above the threshold | run B: 5.9 at start, "host load at failure: 4.6"; run C: 4.2 at start, 2.4 at failure. Probe: emulator above gives the starved line; a phone, an emulator below, and an unknown device give the load only | the load at failure, not at start. Mutation: dropping the emulator test turns the phone and unknown-device claims red |
| Start screen's sentence or "still starting" named; a system dialog quoted; beside the step's message | Real ANR: the app's process paused (`run-as ... kill -STOP`), tapped, and the dump (`T100-anr.xml`) taken with "keepclone isn't responding" up, all package `android`. `failure_context` over it (load passed as 12.0) gave `on screen: a system dialog over the app says "keepclone isn't responding / Close app / Wait"`. Probe: each of the four `StartStop` sentences, "Starting…" with the slow line, the keyboard and System UI named never, the app's own screen named never. Runs B/C: the app's connect screen, nothing named | holds. Mutations: removing the start sentences turns two claims red; counting the keyboard's package as a dialog turns one red |
| Connection-test failure says what the field held and whether the server still answers the host | run B (server stopped after preflight): "the address field reads 'http://10.0.2.2:8191'; the server does not answer the host at http://127.0.0.1:8191/server/info either (... Connection refused)". Run C (`--server-url http://127.0.0.1:8191`, which the emulator cannot reach without a reverse): "the address field reads 'http://127.0.0.1:8191'; the server still answers the host at ..." | right both ways. Mutation: a dead port reported as answering turns red |
| Connect step reads the field back before reporting; a wrong field is retyped (bounded) or fails as typing | runs B, C, D2: `[ok] the address field holds <url>` after a read-back. Probe with a fake device: a mangled address never prints `[ok]`, fails with "the address field would not take 'http://10.0.2.2:8191'" after two attempts; a dropped first character is cleared and retyped, then reported | holds. Mutation: `_set_server_url` typing without the helper turns three claims red |
| Each retry bounded, checks its own state, fails when the state never comes right | probe: typing at most 2 attempts; focus at most `FOCUS_ATTEMPTS` (3) taps per attempt, then types anyway and leaves the decision to the read-back; the wait at most 180 s. No other count changed (`tap_until`, `wait_for_ui`, the timeouts, `step_label`) | holds |
| Toolbox says what a loaded host does and how to read a failure; no row says the messages name the server | `grep -n "rather than the" doc/toolbox.md`: nothing on the branch; line 1243 on main. The row names only the address, the title and the body as read back, which is what the script does (`step_label` is unchanged) | holds |
| (review round 1) A screen with no window fails naming the cause, with the load | app's process paused after a cold launch; `T100-nowindow-probe.py` calls the script's `Device.dump_ui` and `report_failure`. Branch: "no window to read on the device: 3 screen dumps in a row wrote nothing (uiautomator: ERROR: null root node returned by UiTestAutomationBridge.) ...", load 19.5, starved emulator named (`T100-nowindow-paused.txt`). d78782a8 in the same state: a raw `CalledProcessError` from `adb pull` (`T100-nowindow-paused-base.txt`) | holds; fails on the reviewed tip |
| A quiet-host run passes end to end on the emulator | run D2: `GOLDEN PATH: ALL CHECKS PASSED`, `uptime` 11.17 before (the check waited it down to 6.7), 1.00 after | holds |

## Runs

Each against my own stack (`keepclone-t100`, backend on 8191), the
emulator at `10.0.2.2:8191` unless said otherwise.

| Run | `uptime` 1-min before | Command | Outcome | Output |
|---|---|---|---|---|
| A | 1.18 | full build, `--max-load 0` | stopped by the load check after 180 s, before `pm clear` | `T100-runA-maxload0.txt` |
| B | 5.92 | `--skip-build`; backend stopped once the load check began | failed at the connection test: field held the address, server does not answer the host | `T100-runB-server-stopped.txt` |
| C | 4.20 | `--skip-build`, `--server-url http://127.0.0.1:8191` | failed at the connection test: server still answers the host | `T100-runC-device-cannot-reach.txt` |
| D1 | 1.70 | full build | failed at the address step: a stale dump said the connect screen was up (fixed, above) | `T100-runD-full.txt`, `T100-runD-logcat.txt` |
| D2 | 11.17 | full build | **passed**, after waiting the load from 18.9 to 6.7 | `T100-runD2-full.txt` |
| F (round 1, at 82fd15b7) | 6.86 | `--skip-build` | **passed**, load 6.3 at the check, 2.39 after | `T100-r2-runF-full.txt` |

`--help`: `T100-help.txt` and, after round 1, `T100-r2-help.txt`; both
show `--max-load` and the docstring paragraph. `cairn arch check`:
`T100-arch-check.txt` and `T100-r2-arch-check.txt`, "no findings". The
scratch probe after round 1: all 27 claims hold
(`T100-r2-probe-out.txt`). Each commit's pre-commit hook printed "no
findings" three times.

## Changes

- `mobile/tool/golden_path_check.py`: the load reading, the emulator
  test, the check and `--max-load`; the failure context beside every
  failure; the start screen's sentences, the empty-field readings and
  the system dialog's package among the named constants; the
  connection test's two facts; the address through the read-back
  helper with the focus wait and field names; the dump file removed
  before each dump, and a dump that writes no file named as "no
  window to read"; `ET.ParseError` reported. The docstring has the
  flag and a paragraph on load.
- `doc/toolbox.md`: "Host load causes ANRs" no longer says the
  messages name the server; the script's row has a paragraph on a
  loaded host and how to read a failure (naming the address, the title
  and the body as the fields read back), and a `--max-load` line.

## Tests

No Dart, Kotlin or Rust changed, so no `flutter analyze`,
`flutter test`, `cargo` or `gradlew` run. The core library for the
emulator was built with `cargo ndk -t x86_64 ... build --release -p
keepclone-flutter` (NDK 28.2.13676358,
`CARGO_TARGET_DIR={keepclone}/agent2/core/target`) into
the worktree's ignored `jniLibs/`. The probe and the ANR dump were
checked by hand; see the table.

## Documentation

The two passages of `doc/toolbox.md` named in the plan, and the
script's docstring. The keyboard and cold-boot notes (D039) and the
device-check recipes (T101) were left alone.

## Device check

After review round 1:

- Build on emulator-5554: the **debug** build of this branch, the APK
  run D2 made and run F reinstalled (`--skip-build`). The branch
  changes no app code, so it is the app of b1b0a395, with an x86_64
  core library built from b1b0a395. It replaced the release build of
  main 80e25787.
- Account: the one run F created on my own stack at
  `http://10.0.2.2:8191`, since run F passed. That stack has been taken
  down with `down -v`, so the app is joined to an account whose server
  no longer exists. It holds one note, `GpTitle`, in the trash.
- `adb reverse --list`: `tcp:8080 tcp:8080`, put back. Radios on
  (`wifi_on` 1, `mobile_data` 1), never switched.
- The release build of main was not reinstalled, as the lead said.

## Follow-up

Findings to file: none. Both findings were fixed in the task.

Noticed:

- The diagnosis cannot name a screen whose accessibility tree is still
  empty: in D1, "Starting…" was on screen and the tree held no text.
- The stop message and the "likely cause" line beside it say the same
  thing twice in a load-check stop.
- `ANDROID_NDK_HOME` is not set in an agent's shell; the `cargo ndk`
  row assumes it is.

Branch tip after the lead's rewrap commit: c5e83d16 (the task's own commits are d78782a8 and 82fd15b7).
