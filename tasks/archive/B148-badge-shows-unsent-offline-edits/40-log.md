# Log — B148

Executed under the v2.1 lead, on `fix/B148-badge-shows-unsent-offline-edits`
cut from main 37bf1931. The lead's brief took over the status changes, the
store commit and the worked repository's commit (named in `50-result.md`).

## The plan's assumptions, checked at 37bf1931

The plan was read at 4f4693cf; main moved 44 commits since.

```yaml
held:
  - badge on queued alone: sync_status_action.dart:56-58 (was 47-49)
  - _glyphFor health first, healthy idle on the flag: lines 86-104
  - the 46-53 test asserting the hidden badge: now lines 48-55
  - the 138-147 test, "3" and hidden at nothing: now lines 140-149
  - status_fixture.dart derives the flag from queued and owed pictures
  - the core sets the flag whenever a row is queued: account.rs:442-444
    (queued > 0 || owes_edits || owes_uploads), not 648-650 as written
  - the core's half: application_sync.rs:360,
    an_edit_typed_offline_is_in_no_row_and_is_still_owed
  - sync.md: the trap's badge sentence at 505-506 (was 472-473), the
    picture section's "It is not on the badge" at 541 (was 508)
moved:
  - ADR-0032 gained a 2026-10-06 revision (U020, U022) after the plan
    was drafted; `revised:` already ended in 2026-10-06. The new entry
    is dated 2026-10-07, the day it was written, and goes after it.
    Nothing in that entry touches the badge.
```

## The device library

The brief and the plan assumed main's packed library serves. It does not:
main's `jniLibs/` is from 2026-09-22, and the bindings changed since
(last bceb86da, 2026-09-27). `frb_get_rust_content_hash` in that
x86_64 library returns 0x7d55f302; the Dart side expects 1037706019
(0x3dda2323), so the app would stop at launch. The release build in the
main checkout's `core/target/x86_64-linux-android/release/`
(2026-09-27 15:56) returns 0x3dda2323, so that one was packed for
x86_64, with no cargo run. The arm64 slice is main's stale one: the
APK is for the emulator only.

`doc/toolbox.md` has no debug-build row, so the APK is the release
build of the emulator row (`fvm flutter build apk --release
--target-platform android-arm64,android-x64`). It installed over the
debug build already there with `install -r` (both signed with the debug
key), and the account stayed signed in.

## Where the plan was adjusted

- The Badge moved into a small private widget, `_OwedMark`, rather than
  growing `build`: the mobile rules ask for a private widget class over
  inline growth, and its doc comment carries the why (flag, not rows;
  grey). The badge's text colour is `surface`, so a number on the grey
  `onSurfaceVariant` fill stays readable.
- `sync.md`: the trap's last paragraph ended "Offline the pair agrees:
  the headline says the changes are saved on this device", which leaned
  on the empty badge. It is replaced by a paragraph of its own saying
  what the badge reads, the offline dot turning into the count, and the
  grey. The picture section's bold claim now names the badge too.
- The task directory had no `.gitignore`, though the brief said one
  ignores `artifacts-*/`. One was added with that single line, as the
  archived tasks carry (U018's, for example).

## Device step 6 could not show the online dot

Online, leaving the editor is followed by a pass within a second: a
frame taken one second after tapping back (one device-side command, so
no host round trip in between) already shows the check, still fading
back from the upload pulse. The online "arrow with a dot" exists for
less than a second on this setup and was not caught; the widget test
"an edit not sealed yet shows the arrow, with no number" pins it.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran its own probes and mutations. Two nits from the review: nothing tests the badge number colour (surface); ADR-0032 revised: line is 81 columns like ADR-0013 and ADR-0038. Rebased onto main f759ff94 (clean, no overlapping files): tip 6107205a; fvm flutter analyze clean, fvm flutter test +1741 passed on the rebased branch. The artifacts directory keeps its name from the first tip.
