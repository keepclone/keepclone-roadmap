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
- Three files log through `dart:developer`, all from `F116`:
  - `mobile/lib/notes/pictures/attach_pictures.dart` (`attachPictures`,
    a failed attach)
  - `mobile/lib/notes/pictures/blob_image.dart` (`BlobImage`, a failed
    read)
  - `mobile/lib/notes/editor/note_pictures.dart` (`_log`, a failed
    delete)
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

## Open questions (for preparation)

- Where the root listener writes. The rule says the line lands in
  `logcat`. `dart:developer`'s `log`, which the old client forwarded
  to, reaches DevTools and the IDE; as far as this filing knows it
  does not reach `logcat` in a release build. The preparer checks what reaches `logcat` on the device
  (for example `debugPrint`, or the listener writing to both) and
  whether that squares with "never use `print`" (the rule is about
  call sites, and the one listener is the exception it implies).
- Where the setup lives: `mobile/lib/main.dart` calls it before
  `runApp`; the function itself goes where the slice registry allows
  (`app` owns `mobile/lib/*.dart`).

# Goal

`package:logging` is a direct dependency of `mobile/`, the root
listener is set up once at start, and every log call in `mobile/lib/`
goes through a named `Logger`.

# Acceptance Criteria

- `mobile/pubspec.yaml` lists `logging` as a direct dependency.
- `grep -rn "dart:developer" mobile/lib` finds nothing, or only the
  root listener if preparation chooses to forward to it.
- The three call sites above log through a named `Logger` at a level
  matching today's (`level: 1000` is `SEVERE`), with the error and the
  stack trace.
- The root listener is set up once, before `runApp`, and a line from
  it reaches `logcat` on the device (checked by hand, recorded in the
  log).
- The Logging section of `mobile/CLAUDE.md` still holds and names
  where the listener lives.
- The mobile gates in `CLAUDE.md` are clean.

# Evidence

- `mobile/CLAUDE.md`, "Logging"
- `F116`'s `50-result.md`, Follow-up, and its `40-log.md` ("Logging is
  `dart:developer`'s `log` at level 1000")
- `T031`'s `10-description.md`, "style and docs"
- `frontend/pubspec.yaml`, `frontend/lib/core/logging/app_logger.dart`
- The maintainer's decision of 2026-09-23
