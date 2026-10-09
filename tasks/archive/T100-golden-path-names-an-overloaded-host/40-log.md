- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V11 are the lead's defaults, not reviewed. Needs emulator-5554 (one agent at a time, the lead's emulator.lock) and a cargo target for the script's debug build; its run installs the branch's debug build on the emulator and wipes the app (pm clear), so the emulator leaves the release build of main 80e25787: named in the next kickoff.

## Execution (executor, under the lead)

Lead's decisions, as given in the kickoff: V1 to V11 stand as written
(a load check before `pm clear` that stops an emulator run above a
1-minute load of 8, `--max-load N` to override, waiting up to 3 minutes
after build and install; failure messages that name the cause; retries
only where a step reads back what it did; the script presses nothing
to get past a cause it names; standard library only; no committed
Python tests; the threshold is not measured here). Boundaries: only
`mobile/tool/golden_path_check.py` and the two named passages of
`doc/toolbox.md`. The lead took over: the branch cut (from main's hash
b1b0a395, not by name), `roady task start` and `roady task review`
(neither run here), and the commit (given for the task branch).

Assumptions, checked against b1b0a395 before the first edit:

- The script reads as the Analysis says: held. No `os` import, no load
  reading; `pm clear` at 587 is the first device change after
  `build_and_install`; the line numbers match.
- No file under `mobile/lib/` holds "the core did not start": broken,
  harmlessly. `mobile/lib/core/bridge_core_client.dart:81` logs it to
  logcat (`_logger.warning`); it is never on screen, so the script has
  nothing to read there. `StartStop` holds the only start sentences
  on screen: held.
- No Python test in the repository: held. `backend/tool/smoke_test.py`
  is a by-hand check over HTTP, not a test suite.
- `doc/toolbox.md` holds the bullet at 1241-1244 and the row at
  1249-1286, and no other row names the golden path's messages: held.

`cairn context` for both paths: no slice, no binding record, no trap;
T114, D039 and the core tasks named as the plan's "Shared with work in
flight" says.

Setup: `ANDROID_NDK_HOME` is not set in the agent shell; the NDK
`flutter.ndkVersion` names on Flutter 3.41.9 is 28.2.13676358
(`FlutterExtension.kt`), passed on the `cargo ndk` line. Only
`-t x86_64` was built, the emulator's ABI. Own stack: project
`keepclone-t100`, `BACKEND_PORT=8191`, `WEB_PORT=9191`. The app reaches
it at `10.0.2.2:8191`, which needs no `adb reverse`; the lead's
"`adb reverse` for that port" was not needed, and leaving 8191
un-reversed is what makes the device-cannot-reach run below possible.

Shape choices inside the plan:

- The empty-field reading is passed per field (`Server address`,
  `Title`, `Note`, from `connect_screen.dart`'s `labelText` and the
  editor's `hintText`), and the clear-before-typing that
  `_set_server_url` did now runs in `_type_into_field` on each attempt.
  The old clear-after-mismatch did the same work one step earlier.
- The diagnosis reads the last screen the run read (`Device.last_tree`,
  a property over the existing `_last_tree`), not a fresh dump: a
  starved emulator can take seconds per dump, and the last tree is the
  one `require` saved as the snapshot.
- Folded in: `dump_ui` re-raises an `ET.ParseError` after its retries,
  and `main` did not catch it, so that failure printed a traceback and
  no load. `main` now reports it like the other two kinds.

## Runs on emulator-5554

The host was loaded by another executor's builds throughout (T092);
the load swung between 1 and 24 within minutes. Nothing here loaded it
on purpose: the only load from this task was its own `cargo ndk`
x86_64 build (19 s), the stack's image build, and two Gradle debug
builds.

- Run D1, the first full run (load 1.7 before, 2.0 at failure): failed
  at the address step with "no address field on screen", the app
  showing "Starting…" in the screenshot. The step before had printed
  "connect screen is up". Cause: `uiautomator dump` with no window to
  read prints `ERROR: null root node returned by UiTestAutomationBridge.`,
  writes nothing and exits 0, and the pull then reads the previous
  run's `/sdcard/gp_dump.xml`. Shown three ways: logcat put that first
  dump at 04:52:57.9, before the app's process started (04:52:58.1);
  a sentinel file written to a dump path survived a dump taken right
  after `pm clear` and `am start` (`exit=0`, file still `stale`); and
  a loop of dumps after a cleared launch failed once and then read
  every second. The old script was exposed too: it tapped the stale
  field's place and typed blind after 2 s, then printed `[ok] typed`.
  My version read the field fresh and so failed. Fixed in the task:
  `dump_ui` removes the file before each dump, so a failed dump is a
  failed pull and goes through the existing three retries. Not a new
  retry; the count is unchanged.
- D1 also showed a limit of the diagnosis: the failing dump was the
  app's empty tree while "Starting…" was drawn (Flutter publishes no
  semantics on the first dump of a fresh process), so the diagnosis
  named nothing. It names the start screen when the tree carries it, as
  a later dump during a launch did (`content-desc="Starting…"`).
- V8 kept: no run printed "never read focused"; Flutter publishes
  `focused="true"` on the tapped field.
- The address field reads back exactly the typed address
  (`'http://10.0.2.2:8191'`), so the exact comparison holds for the
  labelled field too.

## Review round 1 (reviewer, under the lead)

Detached at d78782a8; base b1b0a395. Diff: the script and the two
named toolbox passages only; no new file. Own stack `keepclone-t100r`
on 8193, taken down with `down -v`. Outputs in the scratchpad,
prefixed `T100-review-`.

Runs on emulator-5554:

| Run | uptime before | Command | Outcome |
|---|---|---|---|
| R1 | 2.29 | full build, `--max-load 0` | stopped after 180 s (loads 2.4-17.2), before `pm clear`; `keepclone.sqlite` 126976 B, 05:01, as before |
| R2 | 3.96 | `--skip-build` | ALL CHECKS PASSED (load 4.0 at the check) |
| R3 | 2.63 | `--skip-build`, backend stopped during launch | failed at the connection test: field read the address; "does not answer the host ... either (Connection refused)"; load 2.3 at failure |
| R4 | 11.37 | `--skip-build`, `--server-url http://127.0.0.1:8193` | waited 10.7 to 6.8, cleared, then failed at launch: `adb pull ... exited 1`, "failed to stat remote object"; load 16.5 at failure, starved emulator named |
| R5 | 24.54 | as R4 | stopped by the default threshold after 180 s (loads 10.8-22.8), "pass --max-load 12" |

Other checks: `--help` shows `--max-load`. Sentinel recipe reproduced
on the first try (`uiautomator dump` after `pm clear` and `am start`:
"null root node", `exit=0`, file still `stale`); with the file removed
first the pull exits 1. Real ANR by `kill -STOP`: all nodes package
`android`, quoted as "keepclone isn't responding / Close app / Wait".
Own scratch probe, 20 claims over the pure parts and the real ANR and
connect dumps: all hold. `server_answers_host` against the live port
says "still answers", against a dead one "does not answer ... either".
`cairn arch check`: no findings. No line over 79. No narration.

Findings:

1. `doc/toolbox.md:1289-1291` says "Typed fields are read back and
   retyped once"; `step_label` (script 1050-1062) types `#gplabel`
   with no read-back, as the plan's Boundaries keep it. The sentence
   claims more than the script does.
2. The dump fix makes a launch window that stays empty for three dumps
   end the run at once with the raw `adb pull ... exited 1` / "failed
   to stat remote object" (R4), not the launch step's 30 s wait. Right
   to fail rather than read a stale screen; but the message names adb,
   not "the screen had no window to read". Above the threshold the
   context line names the starved emulator; below it, nothing does.

Exit: back, for the two above.
- 2026-10-09 lead: review round 1, exit back, 2 findings (low: the toolbox sentence names the label as read back; an empty app window for three dumps ends the run with adb's words, not the cause), no signal; the reviewer ran every probe but a full "still answers the host" device run (shown by calling the function). Emulator after the review: the branch's debug build, joined to no account, on its connect screen; reverse 8080 and radios on.

## Review round 1

Tip after the round: **82fd15b7**, one more commit on d78782a8 (type
chore, scope mobile, T100 named in the body, no `Closes` footer, as the
lead asked).

1. Toolbox sentence: changed. It now names the server address, the
   title and the body as read back and retyped once. The hashtag stays
   unread, as the Boundaries keep `step_label`.
2. No-window message: changed. `dump_ui` keeps its three tries; one try
   is now `_dump_once`, which pulls with `check=False` and raises
   `NoScreenDump` (carrying uiautomator's stdout and stderr) when no
   file was written. After the third such try the run fails with a
   `GoldenPathError`: "no window to read on the device: 3 screen dumps
   in a row wrote nothing (uiautomator: ...), so the app drew nothing
   -- still launching, stopped, or starved". `main` adds the load and,
   above the threshold, the starved emulator, as for every other cause.
   Any other pull or parse failure is raised as before.
   - Dead end: the first version quoted uiautomator's stdout only, and
     the message read "(uiautomator: nothing)". The "null root node"
     line goes to stderr; both are quoted now.
   - Shown with the app's process paused (`run-as ... kill -STOP`)
     after a cold launch, through a scratch probe that calls the
     script's own `Device.dump_ui` and `report_failure`
     (`T100-nowindow-probe.py`). The branch printed the new message
     with "ERROR: null root node returned by UiTestAutomationBridge."
     quoted, load 19.5 at failure, starved emulator named
     (`T100-nowindow-paused.txt`). The same probe on d78782a8, the app
     still paused, ended in the raw
     `CalledProcessError: ... 'pull', '/sdcard/gp_dump.xml' ... exit
     status 1` (`T100-nowindow-paused-base.txt`). Not shown by a whole
     run: the reviewer's R4 depended on timing under load, and pausing
     the app gives the same three empty dumps on demand.

Checks after the round: `--help` (`T100-r2-help.txt`); `cairn arch
check`, no findings (`T100-r2-arch-check.txt`); the scratch probe, all
27 claims hold (`T100-r2-probe-out.txt`). Run F, `--skip-build`, full
path against my own stack on 8191, after waiting for the host (loads
13-19 from other work for about ten minutes): `uptime` 6.86 before,
host load 6.3 at the check, **ALL CHECKS PASSED**, 2.39 after
(`T100-r2-runF-full.txt`). Stack taken down with `down -v`.

## Review round 2 (reviewer, under the lead)

Detached at 82fd15b7. `git diff d78782a8..82fd15b7`: the script's
`dump_ui` (split into `_dump_once`, plus `NoScreenDump`) and the one
toolbox sentence; nothing else. `dump_ui` keeps three tries and its
1 s sleep; parse and other command failures are raised as before.

- Finding 1, closed: `doc/toolbox.md:1289-1291` names the server
  address, the title and the body.
- Finding 2, closed: app paused (`run-as ... kill -STOP`), the script's
  own `Device.dump_ui` and `report_failure` called from a scratch
  probe (`T100-review-nowindow.py`): "no window to read on the device:
  3 screen dumps in a row wrote nothing (uiautomator: ERROR: null root
  node returned by UiTestAutomationBridge.), so the app drew nothing
  -- still launching, stopped, or starved", load 7.7 at failure
  (`T100-review-r2-nowindow.txt`). App resumed afterwards.
- R6, `--skip-build`, own stack `keepclone-t100r` on 8193: `uptime`
  6.65 before, 6.4 at the check, **ALL CHECKS PASSED**, 14.82 after
  (`T100-review-R6-full.txt`). Stack taken down with `down -v`.
- `--help` shows `--max-load`; `cairn arch check`: no findings; no
  narration in the added lines; no script line over 79.

Nits, no action: the reworded toolbox line 1291 is 91 characters in a
paragraph wrapped under 80; `_dump_once` reads any failed pull as "no
window", so an adb transport failure there would be named as one.

Exit: accept.
- 2026-10-09 lead: review round 2, exit accept with 1 nit (a toolbox line over 80; rewrapped by the lead in commit c5e83d16). Round 3 checks the rewrap. Emulator after round 2: the branch's debug build, joined to the reviewer's gone stack account, one note in the trash; reverse 8080 and radios on.

## Review round 3 (reviewer, under the lead)

Detached at c5e83d16. `git diff --stat 82fd15b7..c5e83d16`: only
`doc/toolbox.md`, 3 insertions and 2 deletions; `git diff --word-diff`
shows no word changed, only line breaks in the paragraph. No line over
80 in the script's row (1251-1308). `cairn arch check`: no findings.
No device run.

Exit: accept.
- 2026-10-09 lead: review round 3, exit accept, 0 findings. Tip c5e83d16 on b1b0a395 (current main).
