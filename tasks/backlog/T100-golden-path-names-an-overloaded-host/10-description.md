# Make the golden path say when an overloaded computer, not the app, failed it

# Abstract

When the computer running the emulator is heavily loaded (load average
12-18), the golden path check, the end-to-end run of the app on a
device, fails before its own steps: taps are lost, keys double or drop,
Android reports the app not responding, or the core fails to start
because the keystore answers too late. The check then reports "the
server never answered" or "the field would not take", which sends
whoever reads it after the server or the app. Runs have been lost this
way, and a wrong fix was added and taken out again.

# Context

Found in `F148`'s execution (its `40-log.md`, "Dead ends on the
device", and `50-result.md`, Findings to file, 1). Six runs failed
before anything `F148` touched (enrol or edit) while the host's load
average was 12-18 from other executors' builds. Waiting for a load
below about 6 and rerunning passed. An executor lost the runs and
nearly chased the wrong cause: a tap-until-the-keyboard-is-up retry
was added to `_set_server_url` and taken out again once the load was
seen to be the cause.

```yaml
what_was_seen (F148, emulator-5554, host load 12-18):
  - "hhttp://" typed into the address field (a key doubled)
  - a field that never focused; the first taps on the connect screen
    swallowed, so the address was never typed
  - an ANR over "the core did not start: CoreRefused(
    Failure.secureStoreUnavailable(message: the keystore did not
    answer))" - the probe main.dart draws on a refused start
mobile/tool/golden_path_check.py at 77dfd0f6:
  388-392  require: saves a debug snapshot and raises the message
  413-438  tap_until: re-taps for up to 10 x 2 s, then returns the tree
  600-612  "the server at {url} never answered the connection test, or
           answered with registration closed" - also what a swallowed
           address or a dead start screen produces
  700-723  _type_into_field: types, reads back, retypes once, then
           "the field would not take {text!r}"
  1222-1266 main: require_device, require_server, build, run - nothing
           looks at the host's load or at the start probe's text
doc/toolbox.md:959-1000 the script's row
```

## Candidates (the shape is open)

| Candidate | What it buys | Cost |
|---|---|---|
| **A load check up front** | a run that cannot pass says so before it wipes the app (`pm clear`) and spends minutes | a threshold to choose; `os.getloadavg()` is the host's, not the emulator's |
| **Messages that name the likely cause** | a failure reads "the core did not start: <probe text>" when the start probe is on screen, and a typing or connect failure adds the load at the time | the probe's text becomes something the script reads |
| **Retries where a step's own state allows** | a doubled key is cleared and retyped until it reads back; a connect screen whose address did not take is retyped | hides a real typing defect if unbounded; each retry needs a state it can check |

The obvious default is the first two: they cost little and make every
failure point at its cause. Retries stay per step, bounded, and only
where the step reads back what it did.

## Neighbours

- `T088`: the same shared-host load failing the plain `cargo test`
  gate; a different tool, the same cause.
- `B048` (widened by `F148`'s second finding): the dead start screen
  an app meets on a keystore timeout. When it gains a Try again, the
  golden path can press it instead of failing.
- `D021`, `D034`, `T097` were read: toolbox rows and the bridge
  measurement's example, no overlap.

## Widened, 2026-09-27: the address is never read back

Seen again in `B180`'s execution (its `40-log.md`, run 1, and
`50-result.md`, lines 101-102): the connect screen got
`http://100..02:8080` from `adb input text` under host load, the
script printed `[ok] typed http://10.0.2.2:8080`, and the failure then
surfaced as the server never answering. `_set_server_url`
(`mobile/tool/golden_path_check.py:638-658` at `4f4693cf`) types and
reports success without reading the field back, unlike
`_type_into_field` (717-), which reads back and retypes once. So the
"retries where a step's own state allows" candidate has a concrete
first case: the address field's text is the state, and an `[ok]`
line is only printed for what the field holds. A mangled address is
a starved-emulator symptom and must not read as a server failure.

## Widened, 2026-09-27: an ANR on the first key, the first character dropped

Seen in `F144`'s emulator walk (its `50-result.md`, findings not folded
in): the `dcb097b` debug APK raised an ANR on the connect screen on the
first key event after the server field was focused, twice, on a host
at load ~14, with the main thread running in `libapp`; and both APKs
on the emulator (that one and the branch's) dropped the first character
typed straight after the tap on a field. Likely the debug build's JIT
under load; not reproduced on a quiet host, so unverified as an app
defect.

Two more symptoms of the same cause, and both reach the script as a
typing or connection failure: a dropped first character is what the
read-back in the widening above catches, and an ANR dialog over the
connect screen is one more thing a failure message can name when it
is on screen. The first character lost after a tap also argues for a
settle (the field reads focused) before the first key, bounded like
any other retry.

## Placement: v2.1

A tool for the maintainer and executors, not the app a person uses;
a run on a quiet host passes today.

# Goal

A golden path run that fails because the emulator was starved says
so, and a run that cannot pass does not start as if it could.

# Acceptance Criteria

- The run reports the host's load average at its start, and (if the
  maintainer takes the check) stops before `pm clear` above a
  threshold, saying what the threshold is and how to override it.
- A failure while the start probe says "the core did not start"
  names that text instead of the step's generic message.
- The connection-test and typing failures name the load at the time
  and the likely causes (a starved emulator, swallowed taps) beside
  the server.
- Any retry added is bounded and checks the step's own state.
- The connect step reads the address field back before it reports
  it typed; a field that does not hold the address is retyped
  (bounded) or fails as a typing failure, never as the server's.
- The toolbox row says what a loaded host does to the run.
- A run on a quiet host still passes end to end (the device step).

# Evidence

- `F148`'s `40-log.md` ("Deviations", "Dead ends on the device") and
  `50-result.md` (Findings to file, 1)
- `mobile/tool/golden_path_check.py:388-392, 413-438, 600-612,
  700-723, 1222-1266` at `77dfd0f6`
- `B180`'s `40-log.md` (run 1) and `50-result.md` (101-102), and
  `mobile/tool/golden_path_check.py:638-658` at `4f4693cf`
  (`_set_server_url` prints `[ok] typed` without a read-back),
  2026-09-27
- `F144`'s `50-result.md`, findings not folded in (an ANR on the first
  key into the server field at load ~14; the first character dropped
  after a tap), 2026-09-27
