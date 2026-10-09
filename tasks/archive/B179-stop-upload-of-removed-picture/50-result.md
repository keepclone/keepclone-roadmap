# B179 result

Executed under a lead. The lead took over: the status commands
(`roady task start`, `roady task review`), the store commit, and the
commit of the worked repository (permission passed on for this branch).

## Commit

Branch `fix/B179-stop-upload-of-removed-picture`, cut from main
`e5cdb09b`, rebased by the lead onto `fd8b7c14` (T064 landed; no
conflict), tip `68bc4230`. Four commits, `cdb665c2`, `9bc543c9`,
`c76a4afa` and `68bc4230` (before the rebase `3377b0f2`, `677a75df`,
`b930631f` and `bc356ad6`, the last amended by the lead after review
round 1 with one corrected doc paragraph; the gates below ran at
`b930631f`, and the reviewer ran them again at `bc356ad6` and at
`68bc4230`):

```text
fix(sync): stop uploading a picture removed before it went up

A picture taken off its note, its note deleted forever, or its note's
delete pulled while its upload was out still went up whole, and the
account then deleted it. On a slow link the sync screen read
"Uploading" for minutes with no picture listed, and every other
picture waited behind it.

A writing command or a record step that leaves this device owing a
delete of the address going up now cancels the transfer pass; the
binding drops the call, and the next pass goes on with the rest. A
queued upload whose address owes a delete is skipped.

Closes B179
```

```text
doc(sync): name a removal among what cancels a transfer

The cancel list in attachments.md and the slot table's cancelled row
in application-api.md named only the departures and a sign-out. Kept
apart because B167 rewrites both lines.

B179
```

```text
test(sync): pin that a photo attached again reaches the account

Removing a photo and attaching the same file again before the removal's
delete is sent looked like it could name the deleted address again.
It cannot: each attach seals under a fresh content key, so the bytes
land at a new address that owes no delete.

B179
```

```text
doc(sync): say that a cancelled upload still spends the link

On the emulator at 16 kbit/s a picture removed while it went up still
sent its whole body after the app dropped the call: the phone had
copied it into the closed connection's send buffer. The page said the
removal stops the upload without saying this stops the app, not the
bytes.

B179
```

## Summary

- **Engine** (`keepclone-sync`): `blobs::owes_delete`, one read of
  `blob_deletes` by key. `next_upload` skips an address that owes a
  delete, in the transaction that reads its bytes.
  `SyncEngine::uploading_a_removed_blob` answers whether the call out
  is an upload of such an address; no read while no upload is out.
- **Facade**: `Account::uploading_a_removed_picture`, beside
  `transfer_cancel`.
- **Application**: `stop_upload_of_removed_picture` cancels the pass
  through the existing `cancel_transfer` when the call out is an
  upload (`InFlight::uploading`) and the account answers yes; a failed
  read raises nothing (row 8). Called from `write_and_follow` after a
  write that was not refused and from `after_record_step`, both before
  the status is restated; the transfer's `PassFinished { Cancelled }`
  comes after the command's or step's other events and before the
  record pass's own end.
- Where to look first: `application/transfer.rs`
  (`stop_upload_of_removed_picture`), `keepclone-sync/src/transfer.rs`
  (`next_upload`, `uploading_a_removed_blob`).
- **What it does not do, seen on the device**: the bytes already
  handed to the phone's network stack still go out after the cancel
  (Device check, and Follow-up).

## Acceptance Criteria

| Criterion | Evidence | What it showed |
| --- | --- | --- |
| An upload out whose picture is removed — off its note, its note deleted forever here, or its note's delete pulled — is dropped: nothing waits on its call, the account ends with a marker and no bytes | K1 `a_picture_removed_while_it_goes_up_stops_its_upload`, K2 `a_note_deleted_forever_while_its_picture_goes_up_stops_the_upload`, K3 `a_note_deleted_forever_elsewhere_stops_the_upload_of_its_picture` (`tests/application_transfer.rs`); the device check | Each: the command or record pass raises the transfer's `PassFinished { Cancelled }`, the call's ticket leaves `calls_in_flight`, and after the record pass the server holds the marker and no bytes. All three red at `e5cdb09b` (no cancel event). On the device the app closed the call's socket and the account holds a marker and no bytes; the body already in the socket's buffer still went out (below) |
| An upload not sent yet is not sent once its picture is removed; the pass goes on | K4 `a_picture_removed_before_its_turn_is_not_sent`; engine: `a_picture_named_again_while_its_delete_is_owed_is_kept_and_not_sent` (`keepclone-sync/tests/attachments.rs`) | The pass uploads the first picture, sends no `PUT` of the second, ends as a transfer with 1 uploaded; the second ends as a marker. Red at the base (2 uploaded) |
| A removal leaves alone an upload of a picture a note still names, and any download | K5 `a_keystroke_leaves_the_upload_out_waited_on`, `removing_another_picture_leaves_the_upload_out_waited_on`, `removing_the_picture_a_download_fetches_leaves_it_waited_on`; the existing `a_keystroke_is_answered_while_an_upload_is_out` | The call stays in `calls_in_flight` and the pass ends as a transfer. Green at the base (they pin what does not change); red under the mutations below |
| After the record pass carrying the removal and the next transfer pass, `has_undelivered_work` is false when nothing else is owed | K6 `a_picture_removed_while_it_goes_up_leaves_nothing_owed_after_two_passes`; K2 and K3 end on the same check | False, and `notes_with_pictures_owed` empty, with the dropped call never polled. Red at the base (the transfer stays in flight, so the next `TransferPass` does nothing and the row stays pending) |
| `attachments.md` and `application-api.md` say what a removal does to an upload in flight; `transfer_start`'s doc agrees | `attachments.md` "A removal stops its picture's upload" (trap on `application/transfer.rs` and `keepclone-sync/src/transfer.rs`), the facade surface, the free's paragraph, the cancel list; `application-api.md` `PassFinished` entry and the slot table; `transfer_start`'s doc comment | `cairn context core/crates/keepclone-core/src/application/transfer.rs` lists the new trap |
| On the emulator, U018 step 7 at 16 kbit/s: no bytes at the address, "Everything is synced" within about 15 s | Device check below | **Both held**: a marker and no bytes; the sync screen read "Everything is synced" when first opened, 14 s after the delete was confirmed |
| The core gate is clean | `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test --no-fail-fast` (counts under Tests) | Clean |

Also: K7 `a_picture_stored_just_before_its_removal_is_deleted_after`
(the call polled before the removal, its answer handed in after):
the answer writes and raises nothing, and the next record pass leaves
the marker. Red at the base on "writes nothing" (the pass took the
answer). And the kept claim,
`a_stopped_upload_goes_again_once_a_refused_delete_brings_its_note_back`:
a note deleted forever here while its picture goes up, restored on
another device first; the server refuses the delete, the note comes
back, and the next transfer uploads the picture. Nothing is lost.

### Mutations

| Mutation | Red |
| --- | --- |
| the stop never cancels | K1, K2, K3, K6, K7, the kept claim |
| the stop cancels any upload out, whatever was written | K4, K5 keystroke and other picture, K2 (the `Trash` cancelled it), `a_keystroke_is_answered_while_an_upload_is_out`, `a_record_pass_between_two_steps_runs_and_the_transfer_lands_after_it`, `sync_now_while_a_transfer_is_out_makes_the_next_due_as_it_ends` |
| no upload gate, and the engine answers for a download out too | K5 download |
| `next_upload` does not skip | K4 |
| `after_record_step` does not call the stop | K3 |
| `write_and_follow` does not call the stop | K1, K2, K6, K7, the kept claim |
| `write_and_follow` stops after the status is restated | K1 (a keystroke after the removal raised a `StatusChanged`: the restated status was stale) |
| `after_record_step` raises the cancel after the record pass's end | **none**: in the fake server a pull that applies a page is always followed by another pull, so the step that cancels never ends the pass. The order is in the code and in `application-api.md` only |

## Round 2: the same photo attached again

The question: a person removes a photo and attaches the same file
again (to its note or another) while the removal's delete is still
owed, which offline can be hours. If the second attach named the same
address, veto row 11 would skip its upload, the delete would go, and
other devices would read a deleted picture under a note that shows it.

**It does not name the same address.** The address is the SHA-256 of
the *sealed* bytes (`keepclone-crypto/src/blob_envelope.rs`: "address
= sha256(bytes 0..end)"), and `seal_blob` draws a fresh content key
per blob, so the same file sealed twice lands at two addresses. The
second attach owes no delete, and neither row 11 nor the stop applies
to it.

`a_photo_attached_again_before_its_removal_is_sent_reaches_the_account`
(`tests/application_transfer.rs`, `b930631f`): offline, remove the
photo, attach the same bytes to the same note and to a second note;
online, a record pass and a transfer; another device pulls and
transfers. It asserts the two new addresses differ from the removed
one, the removed one is a marker, both new ones hold bytes on the
account, the other device downloads both, and nothing is owed.

```yaml
at the tip (b930631f):   passed
at the base (e5cdb09b):  passed  (the tip's test file on a throwaway
                         branch at the base, run by name)
```

No fix: the case the lead waived row 5 for does not arise from an
attach. Row 11 stays as is. A note can name an owed address again only
through a write that carries an existing entry (another device's
version, a keep-the-copy), which is the first Follow-up item.

## Changes

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  owes_delete, one read of blob_deletes by key
core/crates/keepclone-sync/src/transfer.rs:
  next_upload skips an address that owes a delete; the new
  uploading_a_removed_blob; transfer_start's doc
core/crates/keepclone-core/src/account/attachments.rs:
  uploading_a_removed_picture, beside transfer_cancel
core/crates/keepclone-core/src/application/transfer.rs:
  stop_upload_of_removed_picture; the module doc; cancel_transfer's
  doc names its callers
core/crates/keepclone-core/src/application.rs:
  write_and_follow calls the stop
core/crates/keepclone-core/src/application/record.rs:
  after_record_step calls the stop
core/crates/keepclone-core/tests/application_transfer.rs:
  K1-K7, the kept claim and the attach-again test; the two tests that
  pinned the upload landing after the removal are replaced (K2, K7);
  the module doc
core/crates/keepclone-sync/tests/attachments.rs:
  the test of a picture named again while its delete is owed now pins
  that it is kept and not sent (veto row 11)
core/doc/architecture/attachments.md:
  the facade surface, the new subsection and trap, the free's
  paragraph; the cancel list (second commit)
core/doc/architecture/application-api.md:
  PassFinished; the slot table's cancelled row and the sentence after
  it (second commit)
```

No message, binding, shell, `Cargo.toml`, migration or ADR change.

## Tests

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test --no-fail-fast:                  1701 passed, 0 failed, 57 ignored
                                            (97 targets), at b930631f
cairn adr check:                            no findings
cairn arch check:                           no findings
```

Run at the base (`e5cdb09b`, tests only): K1, K2, K3, K4, K6, K7 red;
K5's three green; the attach-again test green.

## Device check

Run on 2026-10-09 on `emulator-5554`, image
`google/sdk_gphone16k_x86_64/emu64xa16k:16/BE2A.250530.026.F3/13894323`,
a debug APK over the release core cross-built at `677a75df` (the core
is the same at `b930631f`: round 2 added a test only). One attempt;
the shaping slowed the upload at once. Frames and the counter samples
are in the task directory's `artifacts-b930631f/`. The screen
recording was lost: it was pulled before `screenrecord` had finished
the file, and the copy on the device was removed, so the frames are
screenshots.

```yaml
picture: 480 px noise JPEG, 154 607 bytes
attached:            15:46:23
upload under way:    15:46:29 (cloud-up badge; tc Sent rising ~2 KB/s)
delete confirmed:    15:46:51 (tc Sent 56 408)
sync screen opened:  15:47:05 — "Everything is synced", "Last synced
                     just now", "Nothing is waiting to go out."
                     14 s after the delete, on the first look
account:             one row, deleted = t, bytes null, size_bytes 0
tc Sent after:       still rising ~2 KB/s until about 15:48:00;
                     189 609 at 15:48:11
socket at 15:47:42:  FIN-WAIT-1, Send-Q 29 672, notsent 26 752
```

**The bytes still went.** The app closed the upload's socket (state
`FIN-WAIT-1`: closed by the app), but by then the phone's network
stack already held the rest of the body in that socket's send buffer,
and a closed socket still sends what it buffered. About 133 KB went
out over the 70 s after the delete, the whole picture. The plan's
pass line "the Sent bytes stop rising within a few seconds of the
deletion" failed. What the change does give the person held: the
screen settled in 14 s rather than about 60 s, nothing owed is shown,
the account holds no bytes, and the next transfer is not held behind
the dropped call. The data and the link time are not saved. See
Follow-up.

The commands, as run, each from the repository root of this slot:

```sh
# 1. A stack of this task's own (backend/README.md), not :8080
WEB_PORT=9179 BACKEND_PORT=8179 docker compose -p keepclone-b179 up --build -d
curl localhost:8179/actuator/health

# 2. The core and the APK from this checkout (doc/toolbox.md rows)
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
    cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug \
    --target-platform android-arm64,android-x64
adb -s emulator-5554 install -r mobile/build/app/outputs/flutter-apk/app-debug.apk
adb -s emulator-5554 shell pm clear dev.keepclone.keepclone

# 3. A picture of about 150 KB in the gallery
convert -size 480x480 xc:gray +noise Random -quality 88 B179-picture.jpg
adb -s emulator-5554 push B179-picture.jpg /sdcard/Pictures/B179-picture.jpg
adb -s emulator-5554 shell am broadcast \
    -a android.intent.action.MEDIA_SCANNER_SCAN_FILE \
    -d file:///sdcard/Pictures/B179-picture.jpg

# 4. Join at the network address, not over adb reverse.
#    In the app: server http://10.0.2.2:8179, create an account.
adb -s emulator-5554 shell ip route get 10.0.2.2     # named wlan0

# 5. Shape the uplink (egress) to 16 kbit/s under root
adb -s emulator-5554 root
adb -s emulator-5554 shell tc qdisc add dev wlan0 root tbf \
    rate 16kbit burst 16kbit latency 2000ms

# 6. A new note, the picture attached; once tc Sent rose, the picture
#    opened and deleted from the note; then the sync screen
adb -s emulator-5554 shell tc -s qdisc show dev wlan0   # sampled
adb -s emulator-5554 shell ss -tni dst 10.0.2.2         # the socket

# 7. The account
docker compose -p keepclone-b179 exec -T db psql -U keepclone -d keepclone \
    -c "select ciphertext_hash, size_bytes, deleted, bytes is null as no_bytes from attachment_blobs"

# 8. Undo
adb -s emulator-5554 shell tc qdisc del dev wlan0 root
adb -s emulator-5554 unroot
adb -s emulator-5554 reverse tcp:8080 tcp:8080
docker compose -p keepclone-b179 down -v
```

Left on the device: radios on, no shaping (`tc qdisc show dev wlan0`:
`noqueue` and Android's `clsact`), `adb reverse tcp:8080 tcp:8080`,
adb unrooted. This task's debug build stays installed, joined to an
account on `keepclone-b179`, which is removed; the two B167 pictures
and `B179-picture.jpg` stay in `/sdcard/Pictures`.

## Documentation

- `core/doc/architecture/attachments.md`: "A removal stops its
  picture's upload" (with a trap), the facade surface, the free's
  paragraph, the cancel list.
- `core/doc/architecture/application-api.md`: `PassFinished`, the slot
  table's cancelled row and the sentence after it.
- Doc comments: `transfer_start`, `next_upload`, the application
  transfer module, `cancel_transfer`, `write_and_follow`,
  `after_record_step`.
- Left alone: the sentences about an upload answered 410
  (`attachments.md` "A picture the account deleted is drawn nowhere",
  `application-api.md` about :465, `mobile/doc/architecture/pictures.md`):
  each is about a removal another device made, which still runs on
  (row 7). No ADR sentence says an upload of a removed picture is sent.
- `attachments.md`, in "A removal stops its picture's upload": "The
  cancel frees the app, not the link", what the device check showed
  (`fce4772e`).

## Shared with B167

Files both change: `application/transfer.rs`,
`tests/application_transfer.rs`, `attachments.md`,
`application-api.md`. The first and third commits touch none of
B167's lines (a new function after `cancel_transfer`, a doc line at
the end of `cancel_transfer`'s comment and after the drawings
paragraph; tests in a section below B167's last hunk; docs in sections
B167 does not edit), so they should rebase cleanly. The second commit
edits two lines B167 rewrites and conflicts by design: keep B167's
wording and add "a removal of the picture going up".

Tried in round 1 on a throwaway branch (deleted after): B167's
`b7ca4469` replayed onto `e5cdb09b` (it conflicts with B178 in
`application/transfer.rs`: the module doc and `transfer_arrived`, both
resolved by keeping the drawings and adding `away`), then `3377b0f2`
replayed with no conflict, then `677a75df` with the two expected
conflicts, resolved as:

```text
attachments.md:   A cancel — a sign-out, the server's drop, a removal
                  of the picture going up (below), or `Background` and
                  `GoingAway` unless the call out is an upload already
                  sent (below) — forgets the plan ...
application-api.md slot row: cancelled (Background, GoingAway,
                  sign-out; a kept upload's answer while the app is
                  away; a removal of the picture going up)
the sentence after: ... only that the shell left while a call was out,
                  that the app was still away when a kept upload's
                  answer came, or that the picture going up was removed.
```

`cargo test -p keepclone-core --no-fail-fast` on that tree: 801
passed, 0 failed. After the rebase, `stop_upload_of_removed_picture`
cancels a kept upload (B167's `away`) like any other. No test covers
a removal while a kept upload runs with the app away; it belongs to
the rebase, beside B167's tests.

## Follow-up

- **Finding, for the lead (not filed): a cancelled upload still sends
  its whole body on a slow link.** Proposed title: "Stop sending a
  picture's bytes once its upload is cancelled". Abstract: when the
  app cancels a picture upload (the picture removed, or the app left),
  the phone has usually already copied the body into the connection's
  send buffer, and closing the connection still sends it: on the
  emulator at 16 kbit/s, all 133 KB left over 70 s after the delete.
  A person on a slow or metered link pays the data and the link time
  B179 meant to save, and anything sent beside it waits. Where it
  lives: the native HTTP adapter or the binding's call (a reset rather
  than a close on abort, or a body streamed in small pieces against a
  small send buffer), outside B179's Boundaries ("The binding is not
  touched"). It also bears on B167, whose kept upload relies on the
  same buffering.
- **Noticed** (not filed, not checked for a product path): a delete
  owed for an address is sent even when a note names the address again
  before it goes — `blobs::owed_deletes` reads no notes. Not reachable
  by attaching the same photo again (round 2); the engine test arranges
  it by a direct write. Whether another device's version or a pulled
  keep-the-copy reaches it was not checked.
