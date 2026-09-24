# Log through package:logging in the mobile shell, as its rules say

# Abstract

`mobile/CLAUDE.md` says: never use `print`; use `package:logging` with
a named `Logger` per class, and a `Logger.root.onRecord` listener puts
the line in `logcat`. The `mobile/` tree does not depend on
`package:logging`, so `F116` logged with `dart:developer` instead. The
maintainer, 2026-09-23: add `package:logging` and make it the default
logger; keep the rule.

# Context

## Today

- `mobile/pubspec.yaml` has no `logging`; `mobile/pubspec.lock` holds
  `logging 1.3.0` only as a transitive dependency.
- Three files log through `dart:developer`, all from `F116`, at four
  points:
  - `mobile/lib/notes/pictures/attach_pictures.dart` (`attachPictures`,
    a failed attach)
  - `mobile/lib/notes/pictures/blob_image.dart` (`BlobImage`, a failed
    read)
  - `mobile/lib/notes/editor/note_pictures.dart` (`_log`, a failed
    delete and a failed pick)
- No root listener exists, and `mobile/lib/` has no `print`.
- `F116`'s result named the gap ("A rule and a tree that disagree"),
  and `T031`'s list of nits carries the same line ("mobile/CLAUDE.md
  prescribes package:logging … the tree has neither yet"). This task
  covers the logging half of that line; `T031` keeps the theme-mode
  half.

## The old client

`frontend/` depends on `logging: ^1.3.0` and sets the root up once in
`frontend/lib/core/logging/app_logger.dart` (`setupAppLogging`): level
`ALL`, and every record forwarded to `dart:developer`'s `log` with its
name, level, error and stack trace.

## The dependency

What it buys and costs, in one line: named loggers, levels and one
root listener that decides where every line goes, for one small
pure-Dart package from the Dart team that `mobile/` already pulls in
transitively (no new code in the build, one more direct pin to keep).

## Where a line goes on Android (settled in preparation)

- `dart:developer`'s `log` posts to the VM service's Logging stream:
  DevTools and the IDE see it, `logcat` and `flutter logs` do not, and
  a release build has no service to post to. Today's three calls are
  invisible on a phone.
- Dart's `print` is the engine's `Logger_PrintString`
  (`sky_engine/lib/ui/natives.dart`), which on Android writes to
  `logcat` under the tag `flutter`, in debug and release alike.
  `debugPrint` goes through it, throttled, and is not what the
  `avoid_print` lint flags. So the one root listener writes with
  `debugPrint`; "never use `print`" stays a rule about call sites.
- The rule's clause "which is also where the Rust side's own messages
  land" is not true today: the core writes nothing to `logcat`; only
  `MainActivity.kt` does, under the tag `keepclone`.
- The listener's setup is the `app` slice's (it owns
  `mobile/lib/*.dart`); `main()` calls it before anything else.
  `package:logging` is outside every slice registry, so
  `cairn arch check` has nothing to declare.

# Goal

`package:logging` is a direct dependency of `mobile/`, the root
listener is set up once at start, and every log call in `mobile/lib/`
goes through a named `Logger`.

# Acceptance Criteria

- `mobile/pubspec.yaml` lists `logging` as a direct dependency,
  resolved at `1.3.0`.
- `grep -rn "dart:developer" mobile/lib` finds nothing.
- The four log points above (`note_pictures.dart` logs from two)
  go through a named `Logger` at `SEVERE`, with the error and the
  stack trace, and a test sees each slice's record arrive at
  `Logger.root`.
- The root listener is set up once, before `runApp`; it writes a
  record's level, logger name, message, error and stack trace, and a
  test proves it. A line from it is seen in `adb logcat -s flutter`
  on a device or emulator (checked by hand, recorded in the log).
- No log call writes note content, a label, a key, a recovery phrase
  or a token.
- The Logging section of `mobile/CLAUDE.md` names where the listener
  lives, where its lines land, and how loggers are named; it no
  longer says the core's messages land in `logcat`.
- The mobile gates in `CLAUDE.md` are clean.

# Evidence

- `mobile/CLAUDE.md`, "Logging"
- `F116`'s `50-result.md`, Follow-up, and its `40-log.md` ("Logging is
  `dart:developer`'s `log` at level 1000")
- `T031`'s `10-description.md`, "style and docs"
- `frontend/pubspec.yaml`, `frontend/lib/core/logging/app_logger.dart`
- The maintainer's decision of 2026-09-23
- `sky_engine/lib/ui/natives.dart` in the pinned Flutter (`_print`),
  `mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/MainActivity.kt`
