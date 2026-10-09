# Result — T101

Branch `test/T101-device-check-for-undo-after-delete-forever`, cut at
main c5e83d16; tip `6b004937df0bc8fec88a943f990e184620d5c3fc`.

## Commit

Committed on the task branch under the lead's permission. The lead's
brief took over `roady task ready`, `start` and `review`, the commit,
and the branch's base (main's hash, not its name):

```text
c71146bd test(sync): prove an undo after a pulled delete forever is refused
         (footer: Closes T101)
6b004937 doc(sync): say how a device check holds a pull until a chosen moment
         (body names T101, no keyword)
```

## Summary

F148's step "trash on one device, delete forever on another, press
Undo on the first" could not be run because the 4-second notice is
shorter than the 5-second sync cadence. Three things now cover it:

- two core tests prove the real core refuses the Undo's `Restore` as
  `NoSuchNote` after the deletion was pulled, whether the trash had
  been sent or was still owed;
- the existing widget test (`note_editor_screen_test.dart`, "Undo on a
  note deleted forever meanwhile says so") stands for the sentence;
- a by-hand order that fits the notice: hold the pull by pausing the
  server of a stack of your own, rehearsed on the emulator alone, and
  written as a toolbox bullet; the two-device step is below under
  "Device check", owed to the next phone batch (H1).

## Acceptance Criteria

1. **A written order that fits the notice; the two-device run owed.**
   By the lead's decision on H1 (the workflow's rule: no task waits in
   review for a step only the maintainer can run), the criterion reads:
   the order is written and rehearsed, and the phone-plus-emulator run
   is the next phone batch's, as "Device check" below gives it. The
   order is rehearsed on the emulator (see Tests); the run on two
   devices, with its frame, is not done.
2. **The recipe keeps the Undo device from pulling early without
   removing `adb reverse`.** The hold is a `docker compose pause` of
   the stack's API. Rehearsal run 3 had the emulator joined at
   `http://127.0.0.1:8102` over `adb reverse tcp:8102 tcp:8102`; the
   pull it started on coming back waited 4.9 s on the paused server and
   was answered 3 ms before the unpause command returned. Nothing in
   the recipe touches `adb reverse` or the radios.
3. **The toolbox says how to hold a pull; the step is in this result.**
   `doc/toolbox.md`, "Driving the emulator by hand", new bullet "To
   hold a pull until a chosen moment, pause the server, not the
   device." (after D037's offline bullet). The step: "Device check"
   below. Before the change the section had no bullet about pausing
   the server (checked at c5e83d16).
4. **A core test shows the refusal, trash sent or owed.**
   `core/crates/keepclone-core/tests/application_delete_race.rs`:
   - `an_undo_after_a_delete_forever_pulled_is_refused_as_no_such_note`
     (the trash sent before the laptop deleted the note from its own
     trash; F148's story);
   - `an_undo_of_a_trash_owed_when_the_delete_forever_arrives_is_refused`
     (the laptop trashed and deleted it itself; the phone's trash still
     owed when the tombstone is pulled; the device order).

   Each asserts `Reply::Refused { failure: NoSuchNote { note_id } }`
   naming the note, then that the refusal writes nothing: the note in
   neither list, no notice, after a further pass nothing queued or
   held, and the server holding one deleted row.
   **It can fail:** with `store::forget_record` commented out of
   `apply_tombstone` (`keepclone-sync/src/apply.rs`), both tests fail
   with `left: Done` (the Restore succeeded), and so does the existing
   `a_delete_forever_nobody_raced_...`; reverted, all 8 pass
   (`T101-mutation-forget.txt`). Note ids are random, so the two tests
   ran 20 times: 20 of 20 passed (`T101-repeat-20.txt`).

## Changes

```yaml
core/crates/keepclone-core/tests/application_delete_race.rs:
  module doc: one paragraph for the race the other way round
  PhoneTrash (Sent | Owed), a_note_on_both, trashed_here_deleted_there,
  the_undo_is_refused_and_writes_nothing, and the two tests above
doc/toolbox.md:
  "Driving the emulator by hand": one bullet, holding a pull
```

Nothing under `mobile/lib/`, `mobile/test/` or `core/crates/*/src/`;
`golden_path_check.py` and `second_device.rs` untouched.

## Tests

Outputs are in the session's scratchpad, prefixed `T101-`.

```yaml
cargo fmt --check:                     exit 0 (T101-gate-fmt.txt)
cargo clippy --all-targets -D warnings: exit 0 (T101-gate-clippy.txt)
cargo test --no-fail-fast:             1587 passed, 0 failed, 57 ignored
                                       over 96 result lines
                                       (T101-gate-test.txt); main was
                                       1585 / 57, plus the 2 new
  uptime: 05:59 load 4.05 at the start, 06:02 load 12.34 at the end
cairn adr check:                       no findings (T101-adr-check-2.txt)
cairn arch check:                      no findings (T101-arch-check-2.txt)
model gate, three awk lines:           no output each (T101-awk-1/2/3.txt)
```

**Emulator rehearsal (V8)**, emulator-5554 alone, the app of b1b0a395
(identical to this branch's app), a stack of my own
(`keepclone-t101`, API on 8101) behind a logging proxy on 8102 that
stamps each request line and answer line. The note open in the editor;
the script pressed Home, waited, paused the API, `am start`ed the app,
tapped More, Delete, Delete, unpaused, and pressed the notice's Undo.
Load 1.86 at 06:04:26, just before run 1.

| Run | Joined at | Quiet after Home | App back → trash | Held call | Answer after unpause | Undo |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 10.0.2.2:8102 | one cadence pull 0.9 s after Home, then none for 19.8 s | 3.1 s | 2.9 s | at once (5 ms before the command returned) | 2.4 s into the notice; note back |
| 2 | 10.0.2.2:8102 | none for 10 s | 16.3 s | gave up at 10.0 s; next pull 25 ms later, held 6.0 s | at once | 2.4 s in; note back |
| 3 | 127.0.0.1:8102 over `adb reverse` | none for 16 s | 5.2 s | 4.9 s | at once | 2.4 s in; note back |

What it shows:

- A backgrounded app sends no pass (every run).
- The app back asks at once (0.3 s) and waits on the paused server.
- The unpause lands the waiting pull at once, inside the notice.
- The 10 s bound is no deadline: the next pass asks again at once
  (run 2), so the trash may take as long as it takes.
- Over `adb reverse` the same (run 3).

Without a deletion on another device, the Undo restored the note, as
it should. The sentence itself is owed to the phone batch.
Frame of run 3's end: `T101-frame-after-undo.png` (the list with the
note back).

## Documentation

`doc/toolbox.md`: the one bullet. Left alone: T100's host-load bullet
and golden path row, D037's offline bullet, D039's future bullets.
`mobile/doc/architecture/editor.md` is unchanged: the app did not
change.

## Device check

**The emulator at the end:** the debug build of b1b0a395 (no install
this task), joined to a new account at `http://127.0.0.1:8102` on the
`keepclone-t101` stack, which is down (`down -v`): one note,
"Untitled note / Holdtest", on its Notes list; it shows offline.
`adb reverse tcp:8080 tcp:8080` in place (`tcp:8102` removed); Wi-Fi
and data on, never switched. A check that needs it signed in runs
`pm clear` and joins again.

**For the next phone batch: Undo after a delete forever on two
devices** (V3, V6: the phone trashes and presses Undo; the emulator
deletes forever). A debug build of main on both.

1. Host: a stack of your own,
   `WEB_PORT=9101 BACKEND_PORT=8101 docker compose -p keepclone-t101 up --build -d`.
2. Phone: `adb -s <phone> reverse tcp:8101 tcp:8101`; `pm clear`;
   connect at `http://127.0.0.1:8101`; Create a new account; Show the
   kit, and note the API key and recovery code.
3. Emulator: `pm clear`; connect at `http://10.0.2.2:8101` with that
   API key and recovery code (Connect this device).
4. Phone: create a note, "Undo check"; wait until the emulator's list
   shows it.
5. Phone: open the note in the editor, then press Home. From here the
   phone runs no pass.
6. Emulator: open the note, More, Delete, Delete; open Trash; Delete
   forever on its card and confirm; wait for "Everything is synced".
7. Host: `docker compose -p keepclone-t101 pause backend`.
8. Phone: bring the app back from Recents; the editor shows the note.
   Its pass now waits on the server; there is no rush.
9. Have `docker compose -p keepclone-t101 unpause backend` typed on the
   host. Phone: More, Delete, Delete: "Note moved to trash" with Undo.
10. Host: run the unpause at once. Phone: press Undo while the notice
    is up (4 s from step 9).
11. Expected: "This note was deleted forever." Frame:
    `adb -s <phone> exec-out screencap -p > undo-deleted-forever.png`.
    The note is in neither Notes nor Trash on either device, and no
    copy notice appears.
12. Host: `docker compose -p keepclone-t101 down -v`;
    `adb -s <phone> reverse --remove tcp:8101`.

A miss — Undo pressed before the pull landed — restores the note; by
the plan's reading (not seen here), the deletion then meets an owed
restore and the note comes back as a kept copy with its notice. Delete the copy and start again at step 4 with
a fresh note.

## Follow-up

None filed. Noticed: nothing in the app or the backend logs a sync
request, so the rehearsal needed a proxy of its own to see when a
pass ran.
