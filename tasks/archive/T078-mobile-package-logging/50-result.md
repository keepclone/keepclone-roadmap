# Result — T078

## Commit

```text
chore(mobile): log through package:logging, and put the lines in logcat

The rule said package:logging with a root listener writing to logcat;
the tree had neither, and its four log points used dart:developer,
whose lines reach DevTools only and are gone on a phone. One root
listener now writes every record with debugPrint (logcat, tag flutter)
in debug and release, and each point logs through a named Logger.
The rule also claimed the core's messages land in logcat; they do not.
CoreAnsweredOtherwise printed its whole command and reply, a picture's
plaintext bytes included; it now names their cases only.

Closes T078
```

## Summary

`package:logging` is a direct dependency. `setUpAppLogging` in the new
`lib/app_logging.dart` sets the root level (ALL in debug, INFO in
release) and the one listener, which writes `LEVEL name: message`, then
the error and the stack trace on their own lines, through `debugPrint`.
`main()` calls `bootstrapLogging` first, which sets that listener up
and logs `keepclone <version> starting` from `Logger('main')`.
`CoreAnsweredOtherwise.toString` names the command's and reply's cases
and none of their payload, since a logged error is written through it. The four `dart:developer` points now log at SEVERE
through a private top-level `_logger` per file, named as before:
`attachPictures`, `BlobImage`, `NotePictures`.

## Changes

```yaml
mobile/pubspec.yaml, mobile/pubspec.lock: logging ^1.3.0, direct, with
  the comment every entry carries
mobile/lib/app_logging.dart: new; bootstrapLogging (listener and
  startup line) and setUpAppLogging (root level and listener), writer
  injectable for tests, subscription returned
mobile/lib/main.dart: bootstrapLogging(appVersion:) first
mobile/lib/core/core_client.dart: CoreAnsweredOtherwise.toString names
  cases, no payload
mobile/test/core/core_client_test.dart: a mismatch over an attach with
  bytes prints neither the bytes nor the note
mobile/lib/notes/pictures/attach_pictures.dart: Logger('attachPictures')
mobile/lib/notes/pictures/blob_image.dart: Logger('BlobImage'); message
  unchanged ('$error'), no error object, as before
mobile/lib/notes/editor/note_pictures.dart: Logger('NotePictures'); _log
  gone, both points call _logger.severe
mobile/test/app_logging_test.dart: new; the bootstrap's startup line
  through the listener, the line's shape, error and stack trace, ALL in
  debug, nothing below INFO in release
mobile/test/notes/pictures/blob_image_test.dart: new; reportBroken logs
  a deleted picture, and nothing for one that may still arrive
mobile/test/notes/pictures/attach_pictures_test.dart: the attach point
mobile/test/notes/editor/note_pictures_test.dart: a failing gallery and
  a throwing delete, both points
mobile/CLAUDE.md: Logging — where the listener lives, where lines land,
  how loggers are named, what no log carries; the core claim removed
mobile/doc/slices/app/app.md: file list; trap "dart:developer's log
  never reaches logcat", bound to app_logging.dart and main.dart
doc/toolbox.md: Android row gains `adb logcat -d -s flutter:*` and a
  paragraph on the two tags
```

## Tests

- Six new tests red before the lib/ change (four `No element` on the
  recorded list, one compile failure for the missing file); green
  after. The negative reportBroken test passes either way.
- Review round 1: the mismatch test red under the old `toString`
  (bytes printed); the bootstrap test red with the listener removed and
  with the startup line removed.
- `fvm flutter test`: all passed +1410 on the rebased tip. `fvm flutter analyze`: no
  issues. Format: 0 changed. `cairn arch check`: as the baseline.
- **Not checked by hand in this session (no device); checked on
  2026-09-24, see Device check.** For the next
  APK (toolbox's Android row): install the release build, start the
  app, `adb logcat -d -s flutter:*` should show
  `INFO main: keepclone 0.1.0 starting`.

## Documentation

Updated as listed. `doc/toolbox.md`'s web row about `dart:developer`
is the frontend's and was left alone.

## Follow-up

- Accepted in review (L1): a picker `PlatformException` may carry a
  content URI or a file path into logcat.

- None filed. `Failure.internal` and `Failure.labelNameInUse` carry
  free text and a label name; none of today's four points can see
  them, but a future log point that writes a `CoreRefused` from a
  label or core-internal path would carry it into logcat.

## Device check

```yaml
date:    2026-09-24
by:      the lead's agent
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
device:  emulator-5554
frames:  {keepclone}/screenshots/checks-e6a87a6
```

- **The startup line: PASS.** `adb logcat -d -s flutter:*` after
  launch showed `INFO main: keepclone 0.1.0 starting`, on the debug
  build rather than a release one. Frame: `T078-logcat.txt`.
