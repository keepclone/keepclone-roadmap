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
