# Find a way to run the device check for Undo after delete forever

# Abstract

One of `F148`'s device checks (trash a note, let another device delete
it forever, then press Undo and see "This note was deleted forever.")
cannot be run as written. The Undo notice disappears after 4 seconds,
while the deletion has to go from the phone to the other device and back
through the server, and the 5-second sync interval alone is longer than
that. The task finds an order of steps or a device setting that fits, or
settles that the existing widget test stands as the check.

# Context

Found in the lead's phone batch of 2026-09-27, at dcb097b.
`F148` is done; this step is the one part of its device check never
seen, on the emulator (one device) or on the phone.

Google Keep offers Undo on "Note moved to trash" and none on a delete
forever; what Undo says when another device deleted the note forever
meanwhile is this app's own behaviour (`B174`), and it is the reference
here.

```yaml
the notice (mobile/lib/notes/editor/note_editor_screen.dart, b1b0a395):
  968-985   _sayMovedToTrash: SnackBar(persist: false, action: Undo),
            so it goes by itself after the default 4 s
  995-1023  _undoTheTrash: Restore refused NoSuchNote ->
            "This note was deleted forever."
what is covered already:
  mobile/test/notes/editor/note_editor_screen_test.dart:1737
    "Undo on a note deleted forever meanwhile says so", over a fake
    core: proves the sentence for a NoSuchNote refusal
  no test in core/ sends a Restore after a deletion pulled from another
    device: that the real core answers NoSuchNote there is unproven
the step as written (F148's result, "Emulator step for the next APK
  batch", 5): trash on the first device; the second deletes forever
  and syncs; press Undo on the first
tried on 2026-09-27: the phone "offline" in the editor, the emulator
  purges, the phone trashes, then Sync now and Undo. The phone had
  gone on syncing through a kept-alive connection (D037), so the note
  was already gone before the trash; not a run of the step
```

Decided (preparation, 2026-10-09, under a lead; open to veto in
`30-plan.md`):

- **No device setting holds the notice.** Flutter 3.41.9 (the pin)
  starts the notice's timer from its duration and reads only `persist`
  when it fires (`scaffold.dart` 612-628); accessible navigation
  (TalkBack) only skips the exit animation (446-449). Android's "time to
  take action" is not read by the framework at all.
- **The order: the deletion first, the pull held until after the
  trash.** The Undo device runs no pass while the app is in the
  background (ADR-0021); the other device trashes, deletes forever and
  syncs; the stack's API is paused (a stack of your own); the app comes
  back, and its pass waits on the paused server; the note is trashed;
  the API is unpaused and the pull lands at once; Undo.
- **The real core's refusal is proven by a core test**, in the default
  suite, for a trash already sent and for one still owed when the
  deletion arrives. The widget test stands for the sentence.
- **Where it is written:** the technique (holding a pull until a chosen
  moment) in `doc/toolbox.md`'s by-hand device section, "Driving the
  emulator by hand"; the step in its new order in this task's result,
  where a phone batch takes its steps from.

Not in scope: lengthening the notice in the app to make a check fit.

## Home

Not `T100`: that task is the golden path script's failure messages on
a loaded host; this is a by-hand two-device step, which the script
does not run. Both edit "Driving the emulator by hand"; T100 lands
first.

# Open questions

- May the task go to review with the two-device run owed to the next
  phone batch (tests, an emulator rehearsal, and the phone steps in the
  result), or does it wait for a phone batch? Acceptance Criterion 1
  reserves the other branch for the maintainer. Held in `30-plan.md`.

# Goal

F148's Undo-after-delete-forever check has a recipe that runs on two
devices and ends on "This note was deleted forever.", or a recorded
reason it is left to the tests.

# Acceptance Criteria

- A written order for the step that fits the notice, run once on two
  devices (phone and emulator) with its result and a frame; or the
  maintainer's decision to leave it to the tests, recorded in the
  result.
- The recipe keeps the Undo device from pulling the deletion early
  without removing `adb reverse` (`D037`).
- `doc/toolbox.md`'s "Driving the emulator by hand" says how a by-hand
  check holds a pull until a chosen moment; the step in its new order
  is in this task's result.
- A test in the core's default suite shows that a Restore of a note
  this device trashed is refused as `NoSuchNote` once another device's
  delete forever has been pulled, whether the trash had been sent or
  was still owed.

# Evidence

- The phone batch at dcb097b (a debug build of main, Galaxy S23 with emulator-5554 as the second device, 2026-09-27),
  F148 step 5: not shown. In the variant under *Context*, removing
  `adb reverse` left the phone syncing through its open connection, so
  the note was already gone. No frame was taken.
- `F148`'s `50-result.md`, "Emulator step for the next APK batch", 5,
  and its "Device check"
- `mobile/lib/notes/editor/note_editor_screen.dart:968-1023` at b1b0a395
- `mobile/test/notes/editor/note_editor_screen_test.dart:1737`
- Flutter 3.41.9, `packages/flutter/lib/src/material/scaffold.dart`
  446-449, 612-628; `snack_bar.dart:303`
