# Result — D016

## Commit

Committed on `doc/D016-second-device-check-can-be-followed` in the
agent3 slot, `25aa3341`, on `4e846639` (the lead gave permission to
commit; not pushed). The review round's doc fixes are folded into this
one commit:

```text
doc(sync): let the by-hand second-device check be followed from the app

The toolbox's recipe for playing another device against the app needed
a note id, which no screen shows, and did not say to let the app sync
the note first, where the key and secret come from, or what the app
shows once the text lands. Nobody with only the emulator could finish
it.

The second-device program now also takes the note's title, which must
match exactly one note of the Notes list; none or several stops the run
with a sentence. The id the measurement passes works as before. The
row is rewritten as steps that each read from a screen of the app, and
was followed on the emulator against a stack of its own.

Closes D016
```

Steps the lead's brief took over: `roady task start` and
`roady task review` were not run, and nothing was committed in the
store; the lead does both.

## Summary

- `second_device` (the Rust program that plays device B) takes
  `KEEPCLONE_NOTE_TITLE` beside `KEEPCLONE_NOTE_ID`; exactly one may be
  set. The title is looked up after Open, in the Notes view (not
  archived, not trashed), which is closed again. None, several, or a
  first pull that did not complete each stop with a sentence.
- The id path sends the same commands as before.
- The toolbox row is rewritten as seven numbered steps, each reading
  from an app screen, and was followed on the emulator.

## Acceptance Criteria

| Criterion | Evidence | Result |
| --- | --- | --- |
| Title instead of id; none or several stops with a sentence | Runs against the own stack (below). Unique title: `device B typed and pushed: Record { outcome: Completed }`. No match: `no note in the Notes list is titled 'Shopping' (the list holds 2); …`. Two matches: `2 notes in the Notes list are titled 'Groceries'; give the one to type into a title no other note has`. Both variables: `… are both set; set one of them`. Neither: `KEEPCLONE_NOTE_ID or KEEPCLONE_NOTE_TITLE names the note to type into`. On the base, `second_device.rs:47` reads `named("KEEPCLONE_NOTE_ID")?`, so every title run stops at `KEEPCLONE_NOTE_ID names what this device needs`. | pass |
| Row says where each value comes from | Step 4: `API key:` and `Recovery code:` from "Create a key for a new device"; the `Server:` line is the emulator's spelling, the host uses `http://localhost:<port>`. `grep -c "Create a key for" doc/toolbox.md`: base 0, branch 1. | pass |
| Row says to wait for the sync, how to see it, and why | Step 3: the Sync screen reads "Everything is synced"; the program holds only what its first pull brings. Device check: a note made with the radios off gave `no note … titled 'nsynced'`; the same run after "Everything is synced" completed and the card showed `hello`. | pass |
| Row says what the app shows on landing | Step 6 sets `KEEPCLONE_TEXT='hello '`; step 7: the open editor shows it at the start of the body, `milk` reading `hello milk`, and `hellomilk` without the quoted space. Seen: the editor went from `milk` to `hello milk` with `'hello '`; the reviewer's run with `hello` showed `hellored`. `grep -c "typed and pushed" doc/toolbox.md`: base 0, branch 1. | pass |
| Followed as written on the emulator, own stack, text landed | "Device check" below. | pass |
| Measurement unchanged | `fvm flutter test tool/measure` with the release library against the own stack: `+5: All tests passed!`, `Shell: device B typed and pushed: Record { outcome: Completed }`, on the final binary. `measure.dart` and `core_bridge_test.dart` not touched. | pass |

## Changes

- `core/bindings/flutter/examples/second_device.rs` — `which_note` reads
  the two variables; `titled` checks the first pull, reads every card
  of the Notes view (`live_notes`, `every_card`) and picks the one
  match; `type_into` is the old OpenNote, Edit, SyncPass. The doc
  comment names both variables.
- `doc/toolbox.md` — the `cargo build --release … --examples` row:
  the variables, and the by-hand recipe as seven steps.
- `core/doc/slices/bindings-flutter/bindings-flutter.md` — the
  program's line also names the by-hand check.

## Tests

| Check | Result |
| --- | --- |
| `cd core && cargo fmt --check` | clean |
| `cd core && cargo clippy --all-targets -- -D warnings` | clean |
| `cd core && cargo test --no-fail-fast` | at `25aa3341` (on `4e846639`): 1816 passed, 0 failed, 60 ignored, 101 suites; at `b6d3af49`: 1793 passed |
| `cd core && cargo build --release -p keepclone-flutter --lib --examples` | built |
| `cd mobile && fvm flutter test tool/measure`, release library, `KEEPCLONE_SERVER_URL=http://localhost:8116` | 5 passed |
| `cairn arch check` | exit 0 |

No test runs the program (Boundary; that is T097).

## Device check

Followed the row's seven steps as written, on `emulator-5554`, against
compose project `keepclone-d016` on `:8116` (`8091` in the row).

- Step 1: release APK of `b6d3af49`'s tree (`cargo ndk` both ABIs,
  `flutter build apk --release`), `install -r`, `pm clear`; connected
  at `http://10.0.2.2:8116`, "Create a new account instead", Create
  account, "Not now".
- Step 2: note "Groceries", body `milk`; back to the list.
- Step 3: Sync screen read "Everything is synced", "Nothing is waiting
  to go out."
- Step 4: Account > Devices and keys > "Create a key for a new device":
  "Key for your new device", lines `Server: http://10.0.2.2:8116`,
  `API key: kc_…`, `Recovery code: …`. Values read with
  `uiautomator dump`. "I have saved this".
- Step 5: opened "Groceries", left open.
- Step 6: `KEEPCLONE_NOTE_TITLE='Groceries' KEEPCLONE_TEXT='hello '`
  printed `device B typed and pushed: Record { outcome: Completed }`.
- Step 7: the screenshot taken right after showed the editor's body as
  `hello milk`.
- After the run, the error sentences were reworded (single quotes,
  "the list holds N") and the binary rebuilt. The stop cases above and
  a second successful run (note "nsynced") used the final binary.
- Devices and keys then listed six "Unnamed device" rows after eight
  runs. The two runs with both or neither note variable set stopped
  before the server; the six others enrolled, stopped ones included.
  The row says which runs enrol.
- The device check ran at `b6d3af49`. Review round 1 changed only the
  row's words (a wrapped line, the quoted `'hello '` the run above
  used, and which runs enrol), so the steps were not run again.

Emulator state after this task's run: release build of `b6d3af49`'s
tree, on the removed `keepclone-d016` stack. The reviewer then signed
it out and joined it to its own stack, `keepclone-d016r`, since taken
down; its log entry under "Review round 1" gives the state the
emulator was left in. Not touched in the review round.

## Documentation

- Updated: the toolbox row, the program's doc comment, the slice
  page's one line.
- Left alone: the emulator, debug-build and "Driving the emulator by
  hand" rows, and `golden_path_check.py` (Boundary). The new row links
  to the emulator row instead of copying it.

## Follow-up

None filed.

## Noticed

- In the editor, `adb shell input text` dropped the first character of
  a title typed right after tapping the field ("Unsynced" became
  "nsynced"), as the "Driving the emulator by hand" row already says.
