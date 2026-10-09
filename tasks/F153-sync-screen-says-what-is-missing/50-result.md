# F153 result

Branch `feat/F153-sync-screen-says-what-is-missing`, cut detached from
main's `378ec21f`, rebased by the lead onto `494b8963` (B164 and T076
landed; no shared file, no conflict), then review round 1's fixes:
tip `e5d8095f`. The device check below ran at `8f3c421d`, the same
five commits before the rebase; the gates ran at `e5d8095f` (Tests).

Taken over by the lead: `roady task ready`, `roady task start`, the
commits (permission passed for the task branch; made here), the
reading list, and `roady task review` (not run here). The emulator
step ran on 2026-10-09 ("Device check" below).

## Commit

Committed on the branch:

```text
e5d8095f feat(sync): give a trashed note whose picture was not stored its own way out (F153)
981443fb test(sync): list every indexed note naming a picture not stored              (F153)
5f38c737 feat(sync): say when the server does not hold a picture, and the way out (F153)
287351b0 style(mobile): format the missing-picture tests, and name the tile plainly   (F153)
c6bf7f36 doc(adr): say the sync screen now says what is missing                      (F153)
3618c11a feat(sync): say on the sync screen whether every picture is here            (Closes F153)
23a78f8a feat(sync): name the notes a missing picture is in, and try one again       (F153)
```

## Summary

- **Core.** `Status` gains `notes_with_pictures_not_on_device`,
  `stalled_pictures`, `last_stall_at` and
  `notes_with_pictures_not_stored`, read off the one query the count
  runs (`blobs::not_on_device` answers each address with the notes
  naming it) and the engine's memory of its stalls
  (`Stall { wait, stalled_at }` in `stalled_blobs`) and of its waits
  (`wanted_blobs`). A picture whose bytes did not hash is left out of
  all of it, as a deleted one is; a 404 stays counted (RFC008, option
  a), and its note is named "not stored" unless the note names a
  stalled picture. `trashed_notes_with_pictures_not_stored` says which
  of those notes are in the trash, read by key from their index
  entries and only while one exists (R-f: the lead waived the plan's
  "reads no note it does not read today" for this one read). None of
  the fields moves an axis.
  `Command::TryPictureAgain { hash }` ends one picture's waits, keeping
  their length, and answers `Done`. A drawing's download that lands
  bytes raises `AttachmentsArrived` (V10, folded in).
- **Bindings** regenerated for the message (both halves; stable over a
  second run).
- **Shell.** The healthy idle headline, tooltip and semantics value say
  "Your changes are on the server. Some pictures are not on this device
  yet." under a calm down arrow when nothing is owed and a picture can
  still arrive; what is owed outward wins, activity wins over both. The
  picture line adds the reason and "Tried …" only after a failure and
  not offline. A section "Pictures not on this device yet" lists one
  card per note: "Not downloaded yet.", or for a note whose picture the
  server does not hold "Not uploaded by the device that added it. If
  that device is gone, delete the picture in the note." The note's own
  tiles wear `Icons.refresh` while the status names their picture
  stalled, and a tap retries; a not-stored picture's tile is the plain
  box and opens the viewer, whose Delete takes it off. *Sync now* is
  busy while `isMoving` (healthy and active) and from a tap.
- **Docs** as listed below; ADR-0032's `built_note` (H1).

Where to look first: `SyncEngine::said_of` and `answered_not_stored`
(engine.rs), `not_on_device` (blobs.rs), `_OffersRetry`
(attachment_tile.dart), `_healthySentence`, `picturesFailedFor` and
`pictureMissingSentenceFor` (sync_words.dart).

## Acceptance Criteria

```yaml
1 no "Everything is synced" or check while a picture can still arrive;
  with none missing it does:
    words: "with nothing owed, a missing picture holds "synced" off",
      "with none missing, a settled device is synced again",
      "what waits to go out is said first", "an activity is named over
      missing pictures", "offline over missing pictures is still offline"
    app bar: "pictures not here yet show the down arrow, standing still,
      and never the check" (glyph, tooltip, semantics value, no badge),
      "work owed over missing pictures keeps the up arrow"
    screen: "the headline says the two answers…", "the count falls as
      pictures land, and "synced" comes back with the last"
    red under mm1 (headline) and mm2 (glyph)
2 a picture that can never arrive is not missing, holds nothing off,
  names no note:
    deleted: a_note_naming_only_a_deleted_picture_is_not_listed
      (application_sync.rs; red under m2b); the pin test's new note
      naming only a deleted address (red under m2b)
    bad hash: a_picture_whose_bytes_did_not_hash_is_not_missing_for_the_process,
      a_drawing_handed_bytes_that_did_not_hash_leaves_the_picture_uncounted
      (sync attachments.rs; red under m1)
    the shell reads the count alone for the headline, so nothing it
      leaves out holds it
3 the screen lists the notes; a tap opens the note:
    core: the pin test holds the notes to a walk of every note, open,
      missed and indexed (red under m2); a_missing_picture_names_its_note…
    shell: "each note holding one is a card…", "Open note opens the
      editor on that card's note, under this screen's presence", "the
      section sits after what waits to go out…" (red under mm4)
4 a picture answered "not stored" stays counted and holds the headline
  off; its note's line names the device that added it and the way out;
  its grey tile opens the viewer, whose Delete removes it (RFC008):
    host test: a_picture_never_stored_stays_counted_after_the_longest_waits
      (ten longest waits: counted, note listed and named not stored,
      healthy; once uploaded it lands, every list lets it go, and the
      axes equal the landed status; red under m8 and m14)
    core rule: a_picture_told_not_stored_is_named_with_its_note,
      a_download_that_found_no_route_names_nothing_not_stored (m13),
      a_picture_not_stored_leaves_the_list_once_its_bytes_land,
      a_picture_not_stored_leaves_the_list_once_the_account_answers_deleted,
      a_stall_outranks_not_stored_for_its_picture_and_its_note (m11,
      m12), a_note_whose_picture_stalls_is_not_listed_as_not_stored (m14)
    attaching device: a_picture_refused_as_too_large_holds_no_headline_on_its_own_device
      (queued 0, flag clear, nothing missing, no note not stored; a
      pin, already true at the base)
    shell: the words test "a note whose picture the server does not
      hold says who has not uploaded it and the way out…", the screen's
      "a note whose picture the server does not hold says…" and "once
      the picture lands, its note leaves the section…" (red under mm11);
      the collage's "a picture the server does not hold is a grey box
      that opens the viewer, whose Delete takes it off the note" (red
      under mm12)
    in the trash: a_trashed_note_whose_picture_was_not_stored_is_marked_until_restored
      (red under m16); the screen's "a trashed note whose picture the
      server does not hold names the trash's way out…" (red under mm13)
5 after a failed download the reason, what helps and "Tried …"; the
  count falls:
    core: a_stall_names_its_picture_and_the_time_the_call_gave_up,
      a_second_stall_moves_the_time_and_ending_the_waits_does_not,
      the_time_said_is_the_latest_stall…, a_landed_download_takes_its_picture_off…
      (red under m3a, m3b, m3c, m3e)
    shell: "after a failed download, the reason…", "a try that just
      failed says so", "offline, the headline says why, so nothing is
      added" (red under mm3), the screen's two failure tests; the count
      test above
6 a failed picture's tile shows the retry glyph; a tap asks at once,
  other waits stand; once bytes land every tile draws it:
    core: ending_one_pictures_wait_asks_for_it_and_leaves_the_others_put_off,
      trying_one_picture_again_lets_its_drawing_ask_and_leaves_the_others
      (red under m4), ending_one_pictures_wait_ends_a_not_yet_wait_too
      (m5), a_picture_tried_again_that_stalls_again_waits_twice_as_long,
      trying_again_answers_as_a_drawing_and_does_nothing_without_a_wait
      (m10), a_drawing_that_lands_a_picture_raises_one_arrival_naming_it
      (m6), a_drawing_that_lands_nothing_raises_no_arrival (m7)
    shell: the six "a picture whose download failed, in the note" tests
      (red under mm6, mm7, mm8, mm10); the existing "an arrival makes the
      tiles it names ask again" carries the card behind the editor; "a
      tile that already drew its picture does not load it again" (mm9)
7 Sync now busy while the status reports activity and from a tap, never
  for a scheduled pass:
    "a status reporting activity spins it, and idle gives it back"
    (red under mm5), "an activity on a status that is not healthy does
    not spin it", "a scheduled pass in flight with nothing moving leaves
    the button", and the existing "Sync now spins until the pass it
    asked for is over"
8 docs say what is built, and attachments.md names under its own
  heading that a picture never stored keeps "synced" off for good:
    see Documentation; the heading is "A picture never stored keeps
    "synced" off for good", and `cairn context` hands it to status.rs,
    engine.rs, blobs.rs and transfer.rs; cairn adr check and cairn arch
    check: no findings
9 gates clean, frames drawn, emulator step: gates and frames below; the
  emulator step ran on a shaped link from first screen to retry
  ("Device check")
```

Off every axis (Boundary): a_missing_picture_names_its_note_and_its_stall_and_moves_no_axis
compares health, loudness, severity, remedy, systemic remedy, `queued`
and `has_undelivered_work` with the status once the picture is here
(red under m9); the never-stored test does the same for a picture
named not stored. The keystroke guard holds with pictures missing:
a_steady_keystroke_with_pictures_missing_decodes_no_note_row (red when
the status reads each listed note).

## Changes

```yaml
core/crates/keepclone-sync/src/blobs.rs: BlobsNotOnDevice (with
  not_stored and notes_not_stored); not_on_device answers each address
  with its notes; read_apart answers per note
core/crates/keepclone-sync/src/engine.rs: blobs_not_on_device (refused
  left out), said_of (stalls and their latest instant, "not stored"
  and its notes), answered_not_stored, notes_naming; the count reads it
core/crates/keepclone-sync/src/transfer.rs: Stall; put_off_stalled
  writes the instant; end_picture_wait(address)
core/crates/keepclone-sync/src/lib.rs: the re-export
core/crates/keepclone-core/src/account/attachments.rs, account.rs,
  lib.rs: AttachmentsNotOnDevice, missing_attachments, end_picture_wait
core/crates/keepclone-core/src/application/messages.rs: four Status
  fields, Command::TryPictureAgain, docs (AttachmentsArrived)
core/crates/keepclone-core/src/application/status.rs: the fields
core/crates/keepclone-core/src/application.rs, calls.rs: the handler;
  the drawing's arrival event
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated
core tests: sync attachments.rs (17 new), application_transfer.rs (7),
  application_sync.rs (2), application_index.rs (1), attachments.rs
  (the pin test extended to notes and a deleted-only note)
mobile/lib/core/core_editor.dart: tryPictureAgain
mobile/lib/sync/sync_words.dart: the headline, the failure lines, the
  section words and the not-stored sentence, isMoving
mobile/lib/sync/widgets/sync_status_action.dart: the down arrow; isMoving
mobile/lib/sync/sync_screen.dart: the lines, the section, the button
mobile/lib/sync/widgets/pictures_missing_section.dart: new; a card's
  sentence per note
mobile/lib/notes/pictures/attachment_tile.dart: the retry glyph and tap
mobile/lib/notes/pictures/picture_arrivals.dart: a drawn tile is not
  loaded again; docs
mobile/lib/notes/pictures/picture_source.dart: docs
mobile tests: status_fixture.dart, picture_fixture.dart, sync_words (12
  new), sync_status_action (2), sync_screen (13), attachment_tile (8),
  note_pictures (1)
```

## Tests

In `{keepclone}/agent3` with its own `core/target`;
outputs in the session scratchpad, prefixed `F153-`. At `e5d8095f`
(after the rebase and review round 1, the trashed mark included):

```yaml
cargo fmt --check: clean (F153-r4-fmt.txt)
cargo clippy --all-targets -- -D warnings: clean (F153-r4-clippy.txt)
cargo test --no-fail-fast: 1660 passed, 0 failed, 57 ignored
  (F153-r4-test.txt)
message change: Status.trashed_notes_with_pictures_not_stored; bindings
  regenerated twice with the toolbox command, md5 of the generated
  files equal across the runs (F153-r4-md5-1.txt, F153-r4-md5-2.txt);
  "randomly pick one" with the perl line: nothing
  (F153-r4-collisions.txt); generated files committed
fvm dart format .: 0 changed (F153-r4-format.txt)
fvm flutter analyze: No issues found (F153-r4-analyze.txt)
fvm flutter test: 1914 passed (F153-r4-ftest.txt)
fvm flutter test tool/measure: 5 passed, release library and second
  device, stack keepclone-f153 on :8153 taken down with -v
  (F153-r4-measure.txt)
cairn adr check, cairn arch check: no findings
```

At `8f3c421d` (before the rebase):

```yaml
cargo fmt --check: clean (F153-r-gate-fmt.txt)
cargo clippy --all-targets -- -D warnings: clean (F153-r-gate-clippy.txt)
cargo test --no-fail-fast: 1655 passed, 0 failed, 57 ignored
  (F153-r-gate-test.txt); main 1628/57, +27 new
bindings: generated twice, md5 of the generated files equal across the
  runs (F153-r-md5-1.txt, F153-r-md5-2.txt); "randomly pick one" with
  the perl line: nothing (F153-r-collisions.txt)
fvm dart format .: 0 changed (F153-r-format-1.txt)
fvm flutter analyze: No issues found (F153-r-gate-analyze.txt)
fvm flutter test: 1913 passed (F153-r-gate-ftest.txt); base 1877, +36 new
fvm flutter test tool/measure: 5 passed, against the release library,
  the second device and a stack of this task's own on :8153
  (F153-r-gate-measure.txt; stack keepclone-f153, taken down with -v)
cairn adr check: no findings (F153-r-gate-adr.txt)
cairn arch check: no findings (F153-r-gate-arch.txt)
mutations: listed in 40-log.md (F153-m*.txt, F153-mm*.txt)
not run: the wasm build (bindings.md names no message change as its
  question)
by hand on emulator-5554: "Device check"
```

## Frames for the maintainer

Drawn by a throwaway widget test over the real `SyncScreen`,
`SyncStatusAction` and `NoteEditorScreen` on the fake core, `AppTheme`
light and dark, Roboto and Material Icons from the pinned SDK's cache;
412 x 915 logical at 2x; the test was deleted and never committed.
Paths are relative to this task's directory.

```yaml
at 0f3e9842 (the tip since changed tests only around them):
  (a) healthy, nothing owed, 19 missing, none failed:
    artifacts-0f3e9842/a-missing-none-failed.png
    at font scale 2: artifacts-0f3e9842/a-missing-none-failed-font-2x.png
  (b) the same, a download failed, tried 5 minutes ago:
    artifacts-0f3e9842/b-missing-failed-5-minutes-ago.png
    dark: artifacts-0f3e9842/b-missing-failed-dark.png
  (c) offline with pictures missing: artifacts-0f3e9842/c-offline-missing.png
  (d) 2 changes owed and pictures missing: artifacts-0f3e9842/d-owed-and-missing.png
  the app bar's glyph and sentence for (a)-(d) and for nothing missing:
    artifacts-0f3e9842/app-bar-glyphs.png
  (e) the editor's tiles with the retry glyph:
    artifacts-0f3e9842/e-tile-default-light.png, e-tile-default-dark.png,
    e-tile-fog-light.png, e-tile-fog-dark.png,
    e-tile-default-light-font-2x.png
at d4b0b91b (the tip since changed one test assertion):
  (f) 3 missing, one note whose picture the server does not hold:
    artifacts-d4b0b91b/f-not-stored.png
    dark: artifacts-d4b0b91b/f-not-stored-dark.png
    at font scale 2: artifacts-d4b0b91b/f-not-stored-font-2x.png
  (g) the same with a failed download, tried 5 minutes ago:
    artifacts-d4b0b91b/g-not-stored-and-failed.png
```

The words drawn are V1 (headline), V4 (count, "The connection stopped
while they were downloading. They will download when the connection is
better.", "Tried 5 minutes ago."), V5 ("Pictures not on this device
yet", "Not downloaded yet."), R2 ("Not uploaded by the device that
added it. If that device is gone, delete the picture in the note.") and
V9 (`Icons.refresh`; its spoken name "Image did not download, try
again" is not visible in a frame).

## Device check

**Run on 2026-10-09, 11:44-12:09**, on `emulator-5554`, the debug APK
built from the tip `8f3c421d` (release core packed by `cargo ndk`
with the NDK `flutter.ndkVersion` names, 28.2.13676358), against a
stack of the task's own (`keepclone-f153`, :8153, removed with
`down -v`). The steps as run, from the worktree root:

```sh
# 0. the stack (docker wants a lowercase project name)
WEB_PORT=9153 BACKEND_PORT=8153 docker compose -p keepclone-f153 up --build -d
curl localhost:8153/actuator/health

# 1. the core into jniLibs, the debug APK, a fresh app
#    (ANDROID_NDK_HOME set to the NDK flutter.ndkVersion names)
cd core && cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
adb -s emulator-5554 install -r mobile/build/app/outputs/flutter-apk/app-debug.apk
adb -s emulator-5554 shell pm clear dev.keepclone.keepclone
adb -s emulator-5554 shell am start -W -n dev.keepclone.keepclone/.MainActivity

# 2. device A: join http://10.0.2.2:8153, create an account, keep the
#    API key and recovery code from "Save your recovery kit?". Attach
#    19 pictures across three notes (6, 6, 7): 720 x 720 noise JPEGs
#    of about 465 KB, pushed with adb push to /sdcard/Pictures/ and
#    picked from the gallery; "Everything is synced" followed.

# 3. a picture the server will never hold: radios off, attach one
#    picture (a 1400 x 1400 noise JPEG, 1.7 MB) to a new note, lower
#    the server's per-blob limit under it, radios on. Seen: the note
#    synced, its card's mark read "Too large to upload", and the app
#    bar said "Everything is synced".
adb -s emulator-5554 shell svc wifi disable
adb -s emulator-5554 shell svc data disable
#    (attach the picture in the app)
KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE=500KB WEB_PORT=9153 BACKEND_PORT=8153 \
    docker compose -p keepclone-f153 up -d
adb -s emulator-5554 shell svc wifi enable
adb -s emulator-5554 shell svc data enable

# 4. lose device A, shape the link, join again as device B
adb -s emulator-5554 shell pm clear dev.keepclone.keepclone
adb -s emulator-5554 root
adb -s emulator-5554 shell ip route get 10.0.2.2   # answered: dev wlan0
#    a clsact qdisc (ffff:) was already on wlan0 and eth0, so no qdisc
#    was added; the policer goes on its ingress hook
adb -s emulator-5554 shell tc filter add dev wlan0 ingress protocol ip \
    prio 1 u32 match ip src 10.0.2.2/32 action police rate 16kbit burst 16k drop
#    the same line with eth0
adb -s emulator-5554 shell am start -W -n dev.keepclone.keepclone/.MainActivity
#    join http://10.0.2.2:8153 with the API key and recovery code
```

16 kbit/s and not 24: a 465 KB picture is about 3.7 Mbit, so it
stalls below about 31 kbit/s (D048's rule, size x 8 / 120 s); 16
leaves margin. The policer counted traffic on `wlan0` (793 KB sent,
381 packets dropped by the first stall). The plan's `flowid :1` and
bare `police` were refused by the emulator's `tc` ("What is ":1"?");
`action police` without a flowid is what took.

What the device showed (frames in `artifacts-8f3c421d/` in this
directory):

```yaml
joined (11:56): app bar "Your changes are on the server. Some pictures
  are not on this device yet."; Sync screen the same headline, "Last
  synced just now", "Nothing is waiting to go out.", "20 pictures are
  not on this device yet.", the section with four cards: the Concert
  note "Not uploaded by the device that added it. If that device is
  gone, delete the picture in the note.", the three others "Not
  downloaded yet." Never "Offline", never "Everything is synced"
  (1-joined-sync-screen.png)
first stall (11:58, about 90 s after the join): "The connection
  stopped while they were downloading. They will download when the
  connection is better." and "Tried just now." under the count; the
  not-stored card unchanged (2-download-stalled.png)
open note: the Garden card's Open note opened that note; six plain
  boxes and one with the refresh glyph, spoken "Image did not
  download, try again" (3-note-retry-glyph.png)
retry: a tap took the glyph off that tile at once (the plain box); 64
  s later the glyph stood on another tile of the note, whose download
  had stalled in the schedule's pass, and the tapped tile read "Open
  image". Which call carried the tapped picture is not shown: the core
  writes nothing to logcat, and the backend log names no blob path
count falls (rate raised to 160 kbit/s at 12:00): 19, 18, 16, 14 and
  11 pictures over 3 minutes; "Tried 1 minute ago.", "Tried 2 minutes
  ago." (4-count-falling.png)
way out: the Concert note's tile was a plain box with no glyph
  (5-not-stored-grey-box.png); a tap opened the viewer, "Image" with
  Delete (6-viewer-delete.png); Delete, then Delete in "Delete this
  image?": the viewer closed and the note kept its text. Back on the
  Sync screen its card was gone, "7 pictures are not on this device
  yet." and two "Not downloaded yet." cards (7-after-delete.png)
lifted (12:05, both policers deleted): "Everything is synced" at
  12:08:52, after the stalled pictures' 4-minute put-off ran out
  (8-everything-synced.png)
```

Left on the device: radios on, no `tc` filter, adbd unrooted, `adb
reverse tcp:8080 tcp:8080` laid again (`adb root` had dropped it). The
F153 debug build stays installed, joined to the removed stack's
account (its server is gone, so it will read offline until cleared).
The pushed pictures were deleted from `/sdcard/Pictures`.

The steps after the join: the count raised with `tc filter del dev
wlan0 ingress` and the add line at `160kbit burst 32k`; the shaping
lifted with `tc filter del dev wlan0 ingress` (and eth0), then `adb
unroot` and `adb reverse tcp:8080 tcp:8080`; the stack removed with
`WEB_PORT=9153 BACKEND_PORT=8153 docker compose -p keepclone-f153 down
-v`.

## Documentation

```yaml
core/doc/architecture/application-api.md: the vocabulary
  (TryPictureAgain; AttachmentBytes raises the arrival), "The status"
  (the four fields and their rules), the count's trap, the events
core/doc/architecture/attachments.md: the facade's surface, a bad hash
  left out beside a deleted picture, the trap "A picture never stored
  keeps "synced" off for good" (RFC008: the two cases, what the person
  is told, the way out, the test that pins it), the stall trap's last
  paragraph and the stall's instant
mobile/doc/architecture/sync.md: what the core answers, the busy
  button, the headline table, the surfaces diagram, a section "A
  picture not on this device yet says why, and where it is" (with the
  not-stored card and its way out)
mobile/doc/architecture/pictures.md: the tile's table row and retry, a
  not-stored picture's plain box and viewer, the failed-load trap (a
  drawing's arrival, a drawn tile kept)
mobile/doc/slices/sync/sync.md, mobile/doc/slices/pictures/pictures.md:
  the file lines
doc/adr/0032-what-the-app-says-about-sync.md, doc/adr/README.md:
  built_note only (H1); built stays partial, naming F123's storage
  figure alone (see Follow-up)
left alone: ADR-0032's decision, revisions and table; application-api
  .md's cost table (T093) and refused-transfer paragraph (B099)
```

## Follow-up

- **For D048:** the `tc` lines that worked on this emulator are in
  "Device check" (`action police` on the existing clsact ingress, no
  `flowid`); the plan's spelling was refused.
- **For the maintainer at the accept (H1):** ADR-0032 reads `built:
  partial` because the 2026-09-14 revision's storage figure is not
  drawn (F123); before 2026-10-06 the record said `full` over that same
  gap.
- **For the maintainer at the accept (R-a to R-f):** the defaults taken
  for RFC008's answer are in `30-plan.md`, under "RFC008's answer".
- RFC008's options b, c and d are not built and not filed, as the
  answer says.

## Noticed

- A drawing of an address whose bytes did not hash asks the account
  again (`download_start` reads the stall's put-off, not
  `refused_blobs`); the tile's failed load stays in the image cache,
  so in practice it is asked once per process per surface.
- The lead's stack name `keepclone-F153` is refused by docker compose
  (project names are lowercase); the stack ran as `keepclone-f153`.
