# Log — T078

## Baseline (092874a, before the first edit)

```text
fvm dart format . --set-exit-if-changed   Formatted 206 files (0 changed)
fvm flutter analyze                       No issues found!
fvm flutter test                          +1395: All tests passed!
grep dart:developer mobile/lib            3 imports (attach_pictures,
                                          blob_image, note_pictures)
grep developer.log mobile/lib             3 calls (note_pictures' _log
                                          serves two points)
pubspec.yaml logging                      absent
pubspec.lock logging                      dependency: transitive
package:logging in mobile/lib             none
"Rust side" in mobile/CLAUDE.md           line 129
cairn arch check                          exit 0; 10 findings (unused),
                                          all core/ notices
```

## Red before green

The six new tests were run before any lib/ change: the four log-point
tests failed with `Bad state: No element` on `records.single` (no record
reached `Logger.root` from `attachPictures`, `BlobImage` or either
`NotePictures` point), and `test/app_logging_test.dart` failed to
compile (`lib/app_logging.dart` did not exist). The "may still arrive
logs nothing" test passed red and green alike, as a negative does.

## Notes

- `reportBroken` keeps today's message (`'$error'`) and passes no
  error object, as before: it has no stack trace to give, and the
  listener would otherwise print the error twice. The acceptance
  criterion's "with the error and the stack trace" is met by the three
  points that had them.
- The delete-failure test drives the viewer's Delete through a fake
  `RemoveAttachment` that throws; B101 changes that flow at the same
  time, so the two branches may meet in `note_pictures_test.dart`.
- The core `Failure` variants the four points can see carry hashes,
  sizes, ids and view numbers. `labelNameInUse` carries a label name
  and `internal` a free message, but neither is answered to a picture
  operation.
- The `dart:developer` gate grep matched the new file's doc comment;
  reworded to "the developer library's `log`" so the line reads as the
  plan meant it (no import, no call).
- No device or emulator in this session: the `adb logcat -d -s
  flutter:*` check is left for the maintainer's next APK (50-result.md).

## Done gate (branch tip)

```text
fvm dart format . --set-exit-if-changed   Formatted 209 files (0 changed), exit 0
fvm flutter analyze                       No issues found!
fvm flutter test                          +1404: All tests passed! (+9 new)
grep dart:developer / developer.log lib   nothing (exit 1)
grep "^  logging:" pubspec.yaml           33:  logging: ^1.3.0
pubspec.lock logging                      dependency: "direct main"
package:logging in mobile/lib             app_logging.dart, main.dart,
                                          note_pictures.dart,
                                          attach_pictures.dart, blob_image.dart
setUpAppLogging in main.dart              one call, line 45
"Rust side" in mobile/CLAUDE.md           nothing
print( in mobile/lib                      nothing
cairn arch check                          identical to baseline (10 unused
                                          notices, core/ only)
cairn context mobile/lib/app_logging.dart the new trap is listed
```

## Review round 1

Rebased onto main f14ed83 (`git rebase --onto f14ed83 092874a`), no
conflict; note_pictures.dart had changed on main too.

- M1: the attach and delete points can receive a
  `CoreAnsweredOtherwise`, whose `toString` printed the whole command
  and reply. For an attach that is every byte of the plaintext picture,
  and a mismatched reply can be a note, a recovery kit or a minted API
  key. It now names the cases only (`runtimeType`, which freezed 3 makes
  the case class itself; an edit adds its operation's case). Red first:
  under the old `toString` the new test's actual was
  `CoreAnsweredOtherwise(Command.edit(noteId: note-1, operation:
  Operation.attachPicture(bytes: [201, 202, 203], ...) -> Reply.noteRead
  (...))`. The optional "log the runtimeType for other errors" was not
  taken: the other errors that reach the points (StateError,
  PlatformException, CoreRefused over a picture or session failure)
  carry their useful text in the message.
- L1 (accepted by the reviewer): a `PlatformException` from the picker
  may hold a content URI or a file path in its message, and that goes
  to logcat.
- M2: the listener never being installed in `main()`, or the startup
  line removed, both stayed green. `bootstrapLogging(appVersion:)` in
  `app_logging.dart` now does both and `main()` calls only it; its test
  expects `INFO main: keepclone 0.1.0 starting` through the listener.
  Both mutations went red (`Actual: []`) and green once restored.
  `main.dart` therefore no longer imports `package:logging`: the gate's
  list of importers is four files, not five.
- M3: the device logcat line stays a by-hand step (50-result.md).

Gate after round 1 (rebased tip): format 210 files, 0 changed, exit 0;
analyze no issues; test +1410 all passed; cairn arch check as the
baseline (10 unused core/ notices); no dart:developer/developer.log in
mobile/lib; package:logging in app_logging.dart, note_pictures.dart,
attach_pictures.dart, blob_image.dart; one bootstrapLogging call in
main.dart.
