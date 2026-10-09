# Plan — T101

Prepared under a lead, without the maintainer, at main `b1b0a395`.

## Open to veto

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| V1 | The task lands on three things: a core test for the real core's refusal, the existing widget test for the sentence, and a by-hand recipe whose order fits the notice. | Leaving it to the widget test alone leaves the claim the device step was for (the real core refuses the Restore after a pulled deletion) proven nowhere: no core test sends that Restore. | The widget test alone stands as the check (AC 1's second branch). |
| V2 | The real core's refusal is a core test in `cargo test`, over the fake server (`TwoDevices`), for both orders: the trash already sent, and the trash still owed when the deletion is pulled. | It runs in the gate on every change, needs no backend, and the device order (V3) is the "owed" case while F148's story is the "sent" one. | A `tool/measure` host run: proves the bridge's mapping to `Failure_NoSuchNote` and the real server too, but needs a backend, runs by hand only, and `second_device` cannot delete forever without a change to it (the binary `D016`/`T097` are about). |
| V3 | The order: the Undo device's app in the background (no pass runs); the other device trashes, deletes forever and syncs; the stack's API paused (`docker compose -p <project> pause backend`, a stack of your own); the app back (its pass asks at once and waits on the paused server, up to its 10 s bound); trash the note from the editor; unpause, and the waiting pull lands at once; Undo. | It times the pull to the second, so the 4 s notice fits without racing the 5 s cadence, and it needs no rejoin: it works on `adb reverse`. | The description's first candidate: radios off on a device joined at its network address (D037), trash, radios on, and press Undo after a pass you cannot see; a miss restores the note and leaves a kept copy, and each try costs a fresh note. |
| V4 | The second candidate, a device setting that holds the notice, is closed by reading the pinned Flutter: the timer reads only `persist`. | `scaffold.dart` 612-628 and 446-449 at 3.41.9; nothing in the framework reads Android's "time to take action". | Try TalkBack on a device anyway. |
| V5 | No scripted step through `golden_path_check.py`, and no new committed script. A one-off timing script for the run stays in the scratchpad. | The script is one device and starts with `pm clear`, which signs the device out; a two-device step does not fit it, and `T100` is editing it. A committed tool needs its own toolbox row and tests nobody runs. | A `--undo-after-purge` mode in the script. |
| V6 | The phone trashes and presses Undo; the emulator deletes forever. | F148's step names the phone, and the step was never seen on it. The order works either way round. | The emulator as the Undo device (easier to script). |
| V7 | The toolbox gains one bullet in "Driving the emulator by hand": holding a pull until a chosen moment (background, pause, foreground, unpause), on a stack of your own, with the 10 s bound it must fit inside. The step itself goes in this task's result. | The technique outlives this step; a feature's recipe in the toolbox would be the first of its kind. Device-check steps live in task results today. | A list of feature recipes in the toolbox. |
| V8 | The hold is rehearsed on the emulator alone before the bullet is written: a backgrounded app sends no pass, and a pass held by the pause lands within about a second of the unpause. | A bullet nobody ran is a guess; this part needs no second device. | Write the bullet from the reading and leave the run to the phone batch. |
| V9 | The notice's length in the app is not changed. | The description puts it out of scope, and a check must see what a person meets. | — |

## Held for the maintainer

**H1. May T101 go to review with the two-device run owed?**

Acceptance Criterion 1 asks for a run on the phone and the emulator,
or the maintainer's decision to leave the step to the tests. Agents
reach the phone only in a lead's phone batch. Without one, the
executor can do everything else: the core test, the emulator rehearsal
of the held pull, the bullet, and the phone steps in the result.

- **Wait for a phone batch.** The recipe is seen to end on the
  sentence before it is called done. The task sits in progress until a
  batch runs.
- **Land with the run owed.** The tests prove both halves of the claim
  (the core refuses; the screen says it), the rehearsal proves the
  hold, and the phone steps go in the result for the next batch. This
  is how a check the emulator cannot run lands elsewhere on this board.

Recommendation: land with the run owed, if no phone batch is due
within the milestone; otherwise run it in the next batch. Until
answered, AC 1 stands as written and the executor stops after the
rehearsal with the run owed.

## Analysis

```yaml
the notice, mobile/lib/notes/editor/note_editor_screen.dart (b1b0a395):
  968-985   _sayMovedToTrash: root messenger, persist: false, Undo
  995-1023  _undoTheTrash: core.restore(noteId); CoreRefused NoSuchNote
            -> sayItWasDeletedForever(actLost: false)
            (widgets/say_why_disabled.dart:87-96)
widget test: test/notes/editor/note_editor_screen_test.dart:1737-1749,
  fake core: note.deletedForever(), then Undo -> the sentence
Flutter 3.41.9 (the pin, mobile/.fvmrc), material/scaffold.dart:
  612-628   the timer starts once the entrance completes, for the
            snack bar's duration; on firing it reads only `persist`
  446-449   accessible navigation only drops the exit animation
  the root messenger has no route, so a pushed screen or dialog does
  not pause the timer
the core's passes:
  application/sync.rs:26        INTERVAL_MILLIS 5_000
  application/sync.rs:297-305   passes_run: none unless Foreground
  mobile/lib/sync/sync_clock.dart:39-43   hidden -> Background
  mobile/lib/sync/sync_running.dart:110-140   Background cancels the
            clock; Foreground makes a pass due at once
  keepclone-sync/src/ports.rs:88-91   connect and headers bounds 10 s:
            a call to a paused server fails after 10 s
a pulled deletion, keepclone-sync/src/apply.rs:250-282 apply_tombstone:
  fork::deleted_elsewhere (fork.rs:113-139) keeps an owed edit as a
  copy, except on a note in the trash; then forget_record
a Restore of a forgotten note: application/notes.rs:170 maps
  NoSuchNote | RecordDeleted -> Failure::NoSuchNote
core tests: none sends Restore after a pulled deletion (searched every
  Command::Restore under core/crates/keepclone-core/tests/). Nearest:
  application_delete_race.rs (a delete forever met by a restore, the
  other way round), application_checked.rs (writes beside a page)
doc/toolbox.md 1204-1248 "Driving the emulator by hand": bullets of
  by-hand device facts; D037's offline bullet at 1215-1233
```

## Implementation Strategy

1. **The core test.** Two devices over the fake server; the note on
   both. One device trashes it; the other deletes it forever and
   syncs; the first syncs; its Restore is refused `NoSuchNote` naming
   the note. Once with the trash sent before the deletion, once with
   the trash still owed when the deletion arrives (the device order).
   Where it lives is the executor's pick: beside
   `application_delete_race.rs`'s two-device delete tests, or a file
   of its own.
2. **The rehearsal on the emulator alone** (V8), on a stack of your
   own, the emulator joined at `10.0.2.2:<port>`.
3. **The bullet** in "Driving the emulator by hand", written from the
   rehearsal.
4. **The run** on phone and emulator (V3, V6), when a phone batch has
   both attached; otherwise the steps go in the result (H1).

Rejected: a device setting (V4); a golden path mode (V5); racing the
cadence with radios (V3's alternative); lengthening the notice (V9).

## Files to Modify

```yaml
core/crates/keepclone-core/tests/<the executor's pick>.rs:
  the two Restore-after-a-pulled-deletion tests
doc/toolbox.md:
  "Driving the emulator by hand": one bullet, holding a pull
the task's 40-log.md and 50-result.md (the store)
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the core test; it must fail when what it guards breaks.
3. Rehearse the hold on the emulator (V8).
4. Write the bullet.
5. If a phone batch is available: run the step on phone and emulator,
   with a frame of the sentence. Otherwise write the steps in the
   result as a phone step and stop for H1.
6. Log, result.

## Claims the evidence must show

- The real core refuses a Restore as `NoSuchNote`, naming the note,
  once another device's delete forever has been pulled: with the
  trash sent first, and with the trash still owed.
- A backgrounded app sends no pass.
- A pass held by the paused API lands within about a second of the
  unpause, inside the 10 s bound.
- On two devices, the Undo pressed inside the notice ends on "This
  note was deleted forever." (owed under H1).
- The recipe never removes `adb reverse` to keep a device from
  syncing.

The executor picks how to show each.

## Boundaries

- **No change under `mobile/lib/`, `mobile/test/` or any
  `core/crates/*/src/`.** The step checks the app as it is. A core
  test red at the base is a finding: report it in the result and file
  it; do not fix the core here.
- **The notice keeps `persist: false` and its default length** (V9).
- **`mobile/tool/golden_path_check.py` is not touched** (`T100`'s, and
  V5).
- **`core/bindings/flutter/examples/second_device.rs` is not touched**
  (`D016`, `T097`).
- **In `doc/toolbox.md`, one new bullet in "Driving the emulator by
  hand" and nothing else.** The host-load bullet and the script's row
  are `T100`'s; the keyboard and cold-boot bullets `D039`'s; D037's
  offline bullet stays as it is.
- **Never pause or rebuild the shared `:8080` stack.** The pause is on
  a stack of your own (`backend/README.md`).
- **The emulator only under the lead's lock**; the phone only in a
  phone batch.

## Definition of done

The product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

No Dart change, so no `flutter analyze` or `flutter test` is implied.

Assumptions about the tree, checked before the first edit:

- `_undoTheTrash` is the only Undo of the editor's trash, and maps
  only `NoSuchNote` to the deleted-forever sentence.
- No core test sends a `Restore` after a deletion pulled from another
  device.
- `TwoDevices` can make a second device delete a note forever and
  push it (a shell's `DeleteForever`, or the device's own delete).
- The compose service is named `backend`, so a stack of your own
  pauses it by `docker compose -p <project> pause backend`.
- "Driving the emulator by hand" sits at `doc/toolbox.md` 1204-1248
  before `T100` lands, and holds no bullet about pausing the server.

## Needs a device

The emulator, for the rehearsal (V8), under the lead's lock. The phone
only for AC 1's two-device run; whether the task can finish without it
is H1.

## Shared with work in flight

```yaml
doc/toolbox.md "Driving the emulator by hand":
  T100 (in progress): edits the "Host load" bullet and the golden
    path script's row below the section; lands first, T101 rebases
    onto it
  D039 (backlog): adds keyboard and cold-boot bullets to the section
core test files: T092, T085, T093 name application_index.rs,
  application_sync.rs, keystroke_over_a_session.rs, storage.rs; none
  of them is T101's
no code file shared with an in-progress or ready task
```

## Risks

- **The pull does not land at once on unpause**: the held call timed
  out first (the bound is 10 s from the app coming back). Shown by the
  rehearsal; the bullet then says how long the trash may take.
- **A miss restores the note** (Undo before the pull): the deletion
  then meets an owed restore and the note comes back as a kept copy,
  with its notice. Shown by the copy; delete it and use a fresh note.
- **The trash pushed into a deleted record is held** (set aside on the
  sync screen) rather than dropped. The core test's owed case shows
  what the core does; a held record beside the sentence is a finding,
  not a failed run.
- **Backgrounding does not reach `hidden`** on some launcher, so a
  pass runs while the app is away. Shown by the rehearsal; the radios
  (V3's alternative, D037) are the fallback.
