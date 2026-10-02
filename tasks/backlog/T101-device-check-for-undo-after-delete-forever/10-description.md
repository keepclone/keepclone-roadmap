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

```yaml
the notice (mobile/lib/notes/editor/note_editor_screen.dart, ff4cfbc8):
  846-866  _sayMovedToTrash: SnackBar(persist: false, action: Undo),
           so it goes by itself after the default 4 s
what is covered already:
  mobile/test/notes/editor/note_editor_screen_test.dart:1191
    "Undo on a note deleted forever meanwhile says so", over a fake
    core; the device step is the one that sees the real core refuse
    the restore once the purge has been pulled
the step as written (F148's result, "Emulator step for the next APK
  batch", 5): trash on the first device; the second deletes forever
  and syncs; press Undo on the first
tried on 2026-09-27: the phone "offline" in the editor, the emulator
  purges, the phone trashes, then Sync now and Undo. The phone had
  gone on syncing through a kept-alive connection (D037), so the note
  was already gone before the trash; not a run of the step
```

## Candidate orders (open)

| Candidate | How | Cost |
|---|---|---|
| **Purge first, trash offline** | the phone offline by its radios; the other device trashes, purges, syncs; the phone trashes from the editor, comes online, Sync now, Undo once the pass lands | the pull has to land inside the 4 s left; may take a few tries |
| **Hold the notice for the check** | a device setting that stops an action snackbar timing out (TalkBack's accessible navigation, Android's "time to take action"), if Flutter honours it for `persist: false` | unread whether it does; changes the device, not the app |
| **Leave it to the widget test** | the test at line 1191 stands as the check; the result says so | the real core's refusal is not seen on a device |

Not in scope: lengthening the notice in the app to make a check fit.

## Home

Not `T100`: that task is the golden path script's failure messages on
a loaded host; this is a by-hand two-device step, which the script
does not run.

# Goal

F148's Undo-after-delete-forever check has a recipe that runs on two
devices and ends on "This note was deleted forever.", or a recorded
reason it is left to the widget test.

# Acceptance Criteria

- A written order for the step that fits the notice, run once on two
  devices (phone and emulator) with its result and a frame; or the
  maintainer's decision to leave it to the widget test, recorded in
  the result.
- The recipe takes a device offline by its radios, not by removing
  `adb reverse` (`D037`).
- Wherever device-check recipes live when this is prepared, the step
  is there in its new order.

# Evidence

- The phone batch at dcb097b (a debug build of main, Galaxy S23 with emulator-5554 as the second device, 2026-09-27),
  F148 step 5: not shown. In the variant under *Context*, removing
  `adb reverse` left the phone syncing through its open connection, so
  the note was already gone. No frame was taken.
- `F148`'s `50-result.md`, "Emulator step for the next APK batch", 5
- `mobile/lib/notes/editor/note_editor_screen.dart:846-866` at ff4cfbc8
- `mobile/test/notes/editor/note_editor_screen_test.dart:1191`
