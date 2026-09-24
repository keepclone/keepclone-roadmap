# Plan — T078

## Analysis

```yaml
dependency:
  pubspec:  mobile/pubspec.yaml has no logging
  lock:     logging 1.3.0, transitive (mobile/pubspec.lock)
  dry_run:  "fvm flutter pub add logging --dry-run: logging 1.3.0 (from
             transitive dependency to direct dependency)"
  package:  pure Dart, Dart team, no dependencies, ~470 lines in lib/
  buys:     named loggers, levels, one root listener that decides where
            every line goes
  costs:    one direct constraint to keep; nothing new in the build
  pin:      "^1.3.0, as `pub add` writes it — every entry in this pubspec
             carries a caret"
log_points:                       # every dart:developer call in mobile/lib
  pictures:
    - lib/notes/pictures/attach_pictures.dart   _attachOne, name attachPictures
    - lib/notes/pictures/blob_image.dart        reportBroken, name BlobImage
  editor:
    - lib/notes/editor/note_pictures.dart       _log, name NotePictures;
                                                called from _remove and
                                                addPictures
  every_other_slice: none
  level: 1000 at all four (SEVERE); two pass error and stack trace,
         reportBroken passes '$error' as the message
where_a_line_goes:
  developer.log: VM service Logging stream — DevTools, never logcat;
                 nothing at all in release
  print/debugPrint: engine Logger_PrintString → logcat, tag `flutter`,
                    debug and release
  core: writes nothing to logcat; MainActivity.kt logs under `keepclone`
root: mobile/lib/main.dart, main(), owned by slice `app` (lib/*.dart)
old_client: >
  frontend/lib/core/logging/app_logger.dart, setupAppLogging(): root at
  ALL, every record forwarded to developer.log. Loggers named per class
  ('NoteService', 'BlobImage', 'attachPictures'), usually injected as
  `logger ?? Logger('X')`.
tests_today: none drive a log point
registry: package:logging is outside every slice registry; cairn arch
          check sees no edge and needs no declaration
```

## Implementation Strategy

Decided here; each marked **veto** is a default the maintainer has not
yet seen.

```yaml
listener:            # veto
  choice: one root listener writing with debugPrint, in debug and release
  why: debugPrint is the path to logcat; the rule says logcat
  rejected:
    - forward to developer.log, as frontend/ did — never reaches logcat
    - print in debug, silent in release — F116's reportBroken exists to
      say loudly that a picture is broken, and a release build is what
      the toolbox's Android row installs; release logcat is readable
      only over adb
    - both debugPrint and developer.log — two copies in `flutter run`
      for a DevTools view nobody here uses
level:               # veto
  debug: Level.ALL
  release: Level.INFO
line_shape: "<LEVEL> <loggerName>: <message>, then the error and the
             stack trace on their own lines when present"
logger_names:        # veto
  choice: one Logger per class, or per top-level function where there is
          no class, named as today's `name:` — BlobImage, attachPictures,
          NotePictures
  why: the rule says per class, the old client did it, and logcat reads
       the same before and after
  rejected: per slice ('notes.pictures') — dotted names only mean
            something with hierarchicalLoggingEnabled, which nothing
            here wants; the slice is one grep away from the class
logger_placement: a private top-level `final` in the file that logs; no
                  injection — Logger(name) is the same instance
                  everywhere, so a test listens on Logger.root
startup_line:        # veto
  Logger('main').info with the app version, once, before runApp — the
  line the by-hand logcat check looks for, and where a run starts when
  reading logcat
setup_home: mobile/lib/app_logging.dart, slice app; returns the
            subscription so a test can cancel it, and takes the writer
            so a test can see what would have gone to logcat
```

## Files to Modify

```yaml
mobile/pubspec.yaml, mobile/pubspec.lock: fvm flutter pub add logging, with
  the comment every entry here carries (what it buys)
mobile/lib/app_logging.dart: new; the root level and listener
mobile/lib/main.dart: call it first in main(); the startup line
mobile/lib/notes/pictures/attach_pictures.dart: Logger('attachPictures')
mobile/lib/notes/pictures/blob_image.dart: Logger('BlobImage')
mobile/lib/notes/editor/note_pictures.dart: Logger('NotePictures'); _log
  goes or becomes a one-line severe call
mobile/test/app_logging_test.dart: new; the listener
mobile/test/notes/pictures/attach_pictures_test.dart: the attach log point
mobile/test/notes/pictures/<blob_image or tile>_test.dart: reportBroken
mobile/test/notes/editor/note_pictures_test.dart: the two editor points,
  if the existing harness reaches them cheaply; otherwise one of them
mobile/CLAUDE.md: Logging section
mobile/doc/slices/app/app.md: file list, and a section with a trap
  block binding mobile/lib/app_logging.dart and mobile/lib/main.dart:
  developer.log never reaches logcat
doc/toolbox.md: `adb logcat -d -s flutter:*` beside the existing
  `keepclone:*` line in the Android row
```

## Task Checklist

1. Baseline: `fvm flutter analyze` and `fvm flutter test` in `mobile/`,
   and the gate greps below, before the first edit.
2. `cd mobile && fvm flutter pub add logging`; add the pubspec comment.
3. Tests for the log points first, and see them red: today no record
   reaches `Logger.root` from any of them.
4. Move the four points onto their loggers; keep level SEVERE, the
   message, the error and the stack trace.
5. `app_logging.dart` and its test; call it from `main()`.
6. Docs: `mobile/CLAUDE.md` Logging, `app.md` with its trap, the
   toolbox line.
7. By hand: install a build, `adb logcat -d -s flutter:*`, see the
   startup line; record which build and device in `40-log.md`.

Claims the tests must prove:

- a record from each slice's logger reaches `Logger.root` at SEVERE,
  with the error and the stack trace where there is one
- a `reportBroken` for an error that does not draw broken logs nothing
- the listener's written line carries level, logger name and message,
  and the error and stack trace when the record has them
- in release, a record below INFO is not written

## Boundaries

- `core/` untouched, `packages/keepclone_core/` untouched, no cargo.
- `frontend/` read only.
- No log message carries note text, a title, a label name, key
  material, a recovery phrase or a device token (ADR-0001's property,
  on the client: plaintext never leaves through a log). Logging a
  caught `error` is fine; building a message from a note or a card is
  not.
- No new log points beyond the startup line; no change to what the
  four points say to the person (snack bars, refusals, broken tiles).
- `mobile/CLAUDE.md` keeps "never use `print`"; the `debugPrint` in
  the listener is the one place a line leaves.
- No `// ignore:` for `avoid_print`; if a lint fires, the call is wrong.

## Definition of done

```sh
cd mobile && fvm dart format --set-exit-if-changed .
cd mobile && fvm flutter analyze                # No issues found
cd mobile && fvm flutter test                   # all green
grep -rn "dart:developer" mobile/lib            # nothing
grep -rn "developer\.log" mobile/lib            # nothing
grep -n "^  logging:" mobile/pubspec.yaml       # one line
grep -A2 "^  logging:" mobile/pubspec.lock      # dependency: "direct main"
grep -rln "package:logging" mobile/lib | sort   # app_logging.dart, main.dart,
                                                # attach_pictures.dart,
                                                # blob_image.dart,
                                                # note_pictures.dart
grep -rn "setUpAppLogging\|appLogging" mobile/lib/main.dart   # one call
grep -n "Rust side" mobile/CLAUDE.md            # nothing
cairn arch check                                # clean
```

The listener's function name in the second-last grep follows whatever
the executor names it; the claim is one call, in `main.dart`.
By hand: `adb logcat -d -s flutter:*` shows the startup line.

## Risks

- A record's `error.toString()` is written verbatim. `CoreRefused`
  prints its `Failure`; if a failure variant ever carries plaintext,
  the log carries it too. Today's four points log picture and blob
  failures, which carry hashes and sizes, not content — the executor
  checks the variants those points can see.
- `debugPrint` is throttled and asynchronous: a line written just
  before the process dies can be lost. Acceptable for SEVERE-after-
  catch points; it would not be for a crash reporter, which this is
  not.
- A test that sets up the root listener and never cancels it leaks
  into every later test in the same isolate; the claim "one listener"
  is what the returned subscription protects.
- `Logger.root.level` is global: a test that sets it must restore it.
