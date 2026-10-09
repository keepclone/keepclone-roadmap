# Plan — T100

Prepared under a lead, without the maintainer, at main `7284e180`.

## Open to veto

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| V1 | All three candidates: a load check up front, messages that name the cause, and retries only where a step reads back its own state. | Each covers a symptom the other two miss: the check stops a run that cannot pass, the messages explain a run that failed anyway, the read-back stops a mangled address reading as a dead server. | Messages only, no check and no new retry. |
| V2 | The check stops the run (after the wait in V4); it does not just warn. | The run's first device step is `pm clear`, which signs the device out. A warned run that then fails has wiped the app and spent minutes for nothing. | Warn and run on. |
| V3 | Threshold: the host's 1-minute load average above **8**, an absolute number, overridden with `--max-load N`. | Recorded runs passed below 6 (`F148`) and below 3 (`B180`); they failed at 9-12 (`B180`), ~14 (`F144`) and 12-18 (`F148`); the toolbox says ANRs start above about 10. 8 sits between the last pass and the first failure. The 1-minute average reacts fastest. | 6 (only loads seen to pass); a share of the core count; the 5-minute average. |
| V4 | The check runs after build and install, just before `pm clear`, and waits up to **3 minutes** for the load to fall, printing it as it goes, before it stops. | The script's own debug build raises the load it then reads (`B180`: 9-12 from its own Gradle builds). The 1-minute average falls in about a minute once a build ends, so a wait turns that case into a pass instead of a rerun. | Refuse at once; or check before the build. |
| V5 | The check stops a run only on an emulator. On a USB phone (the S23) the load is printed and the run goes on. Failure messages name a starved emulator only on an emulator. | The phone runs the app on its own CPU; the host only runs `adb` and the script. Every recorded load failure was on `emulator-5554`. | Check both. |
| V6 | The script presses nothing to get past a cause it names: not the start screen's Try again, not an ANR dialog's Wait. It names the cause and fails. | The app already sent the start again twice by itself (`B048`); a start that stopped after that is a finding. Pressing through hides it, and the check walks what a new user meets. | Press Try again once, as `B048`'s note on this task suggested. |
| V7 | The address is typed through the same read-back helper as the title and body (`_type_into_field`, two attempts), with the helper's messages naming which field. | One rule for every typed field; the helper already clears and retypes on a mismatch. | A separate read-back loop inside `_set_server_url`. |
| V8 | Before the first key, the typing helper waits a bounded time for the tapped field to read focused, tapping again if not. On timeout it types anyway; the read-back decides. | `F144`: the first character after a tap is dropped. Unlike `F148`'s removed retry (waiting on the keyboard), this waits on the field's own state and fails nothing by itself. | Keep the fixed 2 s sleep only. |
| V9 | A failed connection test asks the server's `/server/info` again from the host, and says whether it still answers. | It is the one fact that separates "the server" from "the emulator", and it costs one request. | Say only that the preflight probe passed at the start. |
| V10 | No committed tests for the script. | None exists for any Python tool here; nothing in a gate would run them; a new command needs a toolbox row. The pure parts are checked by a scratch probe, the rest by runs. | A stdlib `unittest` file beside the script, with its own toolbox row. |
| V11 | The threshold is not measured in this task. | Measuring means loading the shared host on purpose, which starves other agents' builds and the emulator they may be using. Each run's printed load is the measurement from now on. | The maintainer measures at several loads on a quiet day. |

## Held for the maintainer

Nothing. No question here touches people using the app, is hard to
undo, reaches beyond one by-hand tool, or breaks a written rule.

## Analysis

The script at `7284e180`, `mobile/tool/golden_path_check.py`:

```yaml
preflight, main (1285-1328):
  require_device -> require_server -> build_and_install -> run_golden_path
  nothing reads the host's load; `os` is not imported
  except GoldenPathError / CalledProcessError: prints "GOLDEN PATH FAILED"
require (396-401): saves a snapshot from device._last_tree, raises the
  message; every step's failure goes through it
step_enrol (579-635):
  pm clear (587) is the first thing done to the device
  waits 30 s for "Test connection"; else "the connect screen never
    appeared" -- what a start screen that stopped, or one still
    "Starting…", now produces
  _set_server_url (638-658): taps field 0, sleeps 2 s, clears what is
    not the hint "Server address", types, hides the keyboard, prints
    "[ok] typed {url}" without reading the field back
  tap_until on Test connection (609-620): else "the server at {url}
    never answered the connection test, or answered with registration
    closed"
_type_into_field (717-740): two attempts of tap, sleep 2 s, type,
  read back, clear; then "the field would not take {text!r}"; its
  "no field {index} in the editor" names the editor
step_label (801-810): types "#gplabel" with no read-back; a mangled
  label fails as "no control named 'Create \"gplabel\"'"
```

What the app shows (`mobile/lib/start_screen.dart`, `StartStop`): four
fixed sentences, three with a Try again button; "Starting…" (U+2026)
with a spinner, and "The phone's keystore is slow to answer. Still
trying…" while it retries. The connect screen's empty field publishes
"Server address" as its text (the script already relies on it).

`doc/toolbox.md`:

```yaml
1204-1248 "Driving the emulator by hand":
  1241-1244 "Host load causes ANRs ... the golden path's messages then
    name the server rather than the load" -- false after this task
1249-1286 the script's row: what it needs, that it wipes the app,
  --server-url; nothing on load
```

`T088`'s wording for the same cause in the core's measurement row: "A
guard that fails here is read beside the load (`uptime`): run it again
at a lower load before calling it a regression."

## Implementation Strategy

Three pieces, all inside the script, plus the toolbox row.

**1. Load, reported and checked.** One reading of the host's load
(`os.getloadavg()`, stdlib) used in three places: printed in preflight;
checked after install and before `step_enrol`'s `pm clear`; printed
again on every failure. Whether the device is an emulator is read from
the device, not guessed from the `--device` argument (a run without
`--device` has no serial). The check, on an emulator above
`--max-load`, waits up to 3 minutes for the 1-minute average to fall
and prints it while waiting; if it never falls, it raises a
`GoldenPathError` saying the load, the threshold, that nothing was
cleared, and `--max-load` to run anyway. On a phone it prints the load
and goes on.

**2. Failures that name the cause.** At failure the script already
holds the last screen it read. From it, a diagnosis adds lines beside
the step's message, never in its place:

- the start screen: one of `StartStop`'s sentences, or "Starting…";
  quoted as the app's own words, with the keystore named when it is
  the keystore's sentence
- a system dialog over the app (an ANR): its text, quoted. Only
  Android's own windows count; the keyboard is never named as one
- the host's load, and on an emulator above the threshold, "a starved
  emulator loses taps and keys" as the likely cause

The sentences are grouped with the other names the script reads (the
constants at 94-129), so a reworded sentence is a one-line repair, as
for a renamed button.

The connection-test failure gets two facts of its own: what the
address field held (from the read-back of piece 3), and whether
`/server/info` still answers the host now (V9, reusing
`require_server`'s address swap).

**3. Retries that read back.** `_set_server_url` types through
`_type_into_field` (V7), which gains the bounded focus wait (V8) and
names the field it failed on ("the address field", "the title", "the
body") instead of "the editor". `[ok] typed` is printed only for what
the field read back. The hide-keyboard after the address stays.

Rejected shapes:

- A tap-until-the-keyboard-is-up loop (`F148`'s removed retry): the
  keyboard being up says nothing about which field has the caret.
- Scaling every timeout or `tap_until`'s attempts with the load: it
  makes a starved run slower to fail and still unreliable.
- Reading the emulator's own load over `adb` (`/proc/loadavg` in the
  guest): every recorded failure is tied to the host's figure, and
  nobody has seen what the guest's reads when the host starves it.

## Files to Modify

```yaml
mobile/tool/golden_path_check.py:
  - the load reading, the emulator test, the check and its flag
  - the diagnosis beside require's message, the start sentences
    among the named constants
  - the connection-test failure's two facts
  - _set_server_url through _type_into_field; the focus wait; field
    names in the helper's messages
  - the module docstring's Usage gains --max-load, and one short
    paragraph on what load does to a run
doc/toolbox.md:
  - the script's row (1249-1286): a paragraph on a loaded host -- the
    check, its threshold and flag, the wait, phone vs emulator, and
    "read a failure beside the load it prints; on an emulator, run it
    again at a lower load before calling it the app's or the
    server's"; --max-load in the invocations
  - "Host load causes ANRs" (1241-1244): the clause about the
    messages naming the server is replaced by what the run now says
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Add the load reading and the emulator test; print the load in
   preflight.
3. Add the check and `--max-load` between `build_and_install` and
   `run_golden_path`.
4. Add the diagnosis to the failure path and the start sentences to
   the named constants.
5. Route the address through `_type_into_field`; add the focus wait
   and the field names.
6. Give the connection-test failure its two facts.
7. Check the pure parts with a scratch probe (not committed): the
   diagnosis over hand-made trees, the check's decision on given
   loads and device kinds.
8. Update the docstring and the two toolbox passages.
9. On the emulator, with a stack of your own: a quiet-host run passes
   end to end; a run with `--max-load` below the current load stops
   before `pm clear` with the app's data left as it was; a focused
   field reads focused (if it never does, drop V8 and log it).
10. Log, result.

## Claims the evidence must show

- The check stops before `pm clear`: after a stopped run, the device
  still holds what it held before.
- The check does not stop a run on a phone. (A phone run is optional;
  without one, show the decision on a phone's reading from the probe.)
- A wait that ends below the threshold goes on to a passing run.
- A failure prints the load at failure, not the load at start.
- The diagnosis names a start-screen sentence when one is on screen,
  quotes a system dialog when one covers the app, names nothing when
  the screen is the app's own, and never names the keyboard.
- `[ok] typed` never prints for an address the field does not hold;
  a field that never holds it fails as a typing failure naming the
  address field, after a bounded number of attempts.
- The connection-test failure says whether the server still answers
  the host, and is right both ways.
- A quiet-host run on the emulator passes end to end.

The executor picks how to show each; a mutation that removes the
claimed behaviour should turn its evidence red.

## Boundaries

- **Nothing outside `mobile/tool/golden_path_check.py` and
  `doc/toolbox.md`.** The app's sentences are read, never changed; no
  change to `mobile/lib/`, `mobile/test/`, `core/` or `backend/`. No
  lengthening of the app's notice or start timings to suit the
  script.
- **No new retry outside the typing helper and its focus wait.**
  `tap_until`, `wait_for_ui`, the step timeouts and `step_label`'s
  typing keep their counts and bounds. A run under load should fail
  sooner and clearer, not try harder.
- **The script presses nothing to get past a cause it names** (V6).
- **`require_device`, `require_server` and `require_packed_core` keep
  their checks and messages.** A stale core library is `T114`'s.
- **Standard library only.** No new Python dependency.
- **Do not load the shared host on purpose,** and do not run against
  the shared `:8080` stack: bring up a stack of your own as the
  script's docstring and `backend/README.md` say.
- **In `doc/toolbox.md`, only the two passages named.** The keyboard
  and cold-boot notes are `D039`'s; device-check recipes are `T101`'s.

## Definition of done

The product checks the paths imply (`doc/toolbox.md`):

```sh
cd mobile && python3 tool/golden_path_check.py --help
cd mobile && python3 tool/golden_path_check.py \
    --server-url http://10.0.2.2:<your stack's port>
```

No Dart, Kotlin or Rust changes, so no `flutter analyze`, `flutter
test`, `cargo` or `gradlew` run is implied.

Assumptions about the tree, checked before the first edit:

- The script is as the Analysis reads it at `7284e180`: no load
  reading, no `os` import, `pm clear` at 587 is the first device
  change after `build_and_install`.
- No file under `mobile/lib/` holds "the core did not start";
  `StartStop` in `mobile/lib/start_screen.dart` holds the only start
  sentences.
- No Python test exists anywhere in the repository.
- `doc/toolbox.md` holds the bullet at 1241-1244 and the row at
  1249-1286, and no other row names the golden path's messages.

## Needs a device

Yes. Checklist step 9 needs the emulator (or a phone for everything but
the stopping check, which is emulator-only). Without one the task stops
after step 8 with the code and the docs done and the device claims
owed; it cannot go to review that way, since a quiet-host pass is an
acceptance criterion.

## Shared with work in flight

```yaml
doc/toolbox.md:
  T092, T085, T093, T087: core rows (the keystroke and test rows); a
    different section, a rebase at most
  T101 (backlog): "Driving the emulator by hand" may take its recipe;
    no order needed, T100 can land first (one device, no pick pending)
  D039 (backlog): the emulator rows beside the bullet T100 edits
  T114 (backlog): the script's row
mobile/tool/golden_path_check.py:
  T114 (backlog, no milestone): main's preflight; whichever lands
    second adds its check beside the other's
no code file shared with an in-progress or ready task
```

## Risks

- **8 refuses runs that would pass.** Loads between 6 and 9 were never
  recorded. What would show it: a run stopped at 8-9 that passes with
  `--max-load 9`. The flag is the escape; the result records each
  run's load.
- **Flutter does not publish `focused` on the field.** The wait then
  always times out and adds its bound to every typed field. Shown by
  the quiet run; then V8 is dropped and logged.
- **The dialog test fires on something that is not a dialog**, such as
  the keyboard's window or a toast. Shown by a diagnosis on a passing
  screen in the probe; only Android's own window packages count.
- **A sentence in `StartStop` is reworded later** and the script stops
  naming it. The failure still reads as before ("the connect screen
  never appeared"), so nothing turns false; the named constants make
  it a one-line repair.
- **The 3-minute wait under a long build elsewhere** spends 3 minutes
  then stops. It prints the load while waiting, so the person sees why.
