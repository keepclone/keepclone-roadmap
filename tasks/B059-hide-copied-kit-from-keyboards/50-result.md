# B059 result

## Commit

On branch `fix/B059-hide-copied-kit-from-keyboards`, cut from b3bf7035;
the hash is in the lead's report. Steps this brief took over from the
`task-execute` skill:

- status changes: the lead ran `roady task start`; no `roady task`
  status command was run here, and nothing was committed in the store.
  The lead commits this file and `40-log.md`.
- commit: committed on the task branch by permission passed on by the
  lead; no message is proposed here.
- escalation: signals go to the lead, not the maintainer.

## Summary

Every copy of the recovery kit now goes over the app's own method
channel to a small Kotlin handler that sets
`android.content.extra.IS_SENSITIVE` on the clip, on every Android
version. The three copy paths in the kit dialog are routed: `Copy and
close`, the selection toolbar's Copy (a `contextMenuBuilder` that swaps
only the Copy item's action) and a keyboard's copy shortcut (an
`Actions` override of `CopySelectionTextIntent`). None reaches
`Clipboard.setData`. A refused copy still closes the dialog and records
the kit saved, and now logs the error's type. No dependency.

## Acceptance Criteria

| criterion | evidence | what it showed |
|---|---|---|
| the three copy paths put the text on the clipboard with the extra set, on every version; none through `Clipboard.setData` | Dart: `account_screen_test.dart` group "is copied only marked sensitive" (by Copy and close / by the selection toolbar / by a keyboard shortcut) checks the text reached `keepclone/sensitive_clipboard` and nothing reached `Clipboard.setData`. Kotlin: `SensitiveClipboard.kt` puts the extra on the clip's description with no version branch | pass on the branch. On the base dialog all three fail, plus "is recorded as saved when it is copied out" (`+22 -5`). Removing the `Actions` fails the shortcut test alone; removing `contextMenuBuilder` fails the toolbar test alone. The Kotlin half is proven by the APK build and the handset steps below |
| a refused copy leaves the dialog as today, and logs a line with no part of the kit | test "a copy the platform refuses still records it saved and leaves, with a log line that holds none of it": the channel throws a `PlatformException` whose message holds the recovery code; the test checks one save, the screen beneath, one WARNING record, and that its message and error hold neither key, code nor server | pass. Fails on the base (no record). Logging `$error` instead of its type fails it |
| handset check recorded | not run: no device (lead's brief). Steps below, for the maintainer | — |
| `auth.md` says what marks the copy, what it does and does not stop, what the handset showed | `mobile/doc/architecture/auth.md`, new trap section "Flutter's clipboard cannot mark a copy sensitive" | says the first two; says the handset check has not been run. That line is replaced with the handset's result |
| no new dependency | `git diff b3bf7035 -- mobile/pubspec.yaml mobile/pubspec.lock mobile/android/app/build.gradle.kts` | empty |
| analyze, test clean, the APK builds | see Tests | see Tests |

## Changes

```yaml
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/SensitiveClipboard.kt (new):
  the handler: one method, "copy"; a plain-text clip labelled
  "Recovery kit", the IS_SENSITIVE extra by its key (no API-33
  constant), setPrimaryClip. Errors carry a code and the exception's
  class name, never the text. Logs nothing.
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/MainActivity.kt:
  configureFlutterEngine registers it; onCreate unchanged
mobile/lib/auth/sensitive_clipboard.dart (new):
  copySensitive(text) over 'keepclone/sensitive_clipboard'; doc says
  what it returns, throws, and what the mark does not stop
mobile/lib/auth/recovery_kit_dialog.dart:
  _saveIt copies through copySensitive and logs a refusal's type;
  the SelectableText gets contextMenuBuilder and an Actions override.
  _saveIt's order and its one-pop guard are unchanged
mobile/test/auth/account_screen_test.dart:
  _clipboardOf answers both channels and records each apart; four new
  tests; the copy and pop-once tests hold the marked copy open
mobile/doc/architecture/auth.md:
  the clipboard bullet becomes the trap section; the secret-field
  section keeps the reveal-gives-Copy fact
mobile/doc/slices/auth/auth.md:   the listing names sensitive_clipboard.dart
mobile/doc/architecture.md:       MainActivity's line names the channel
```

## Tests

| check | result |
|---|---|
| `cd mobile && fvm dart format .` | 0 changed |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | All tests passed (+2025) |
| `cd mobile && fvm flutter build apk --debug --target-platform android-arm64,android-x64` | `✓ Built build/app/outputs/flutter-apk/app-debug.apk`, exit 0, no lint warning in the output; `SensitiveClipboard` is in the dex |
| `cairn arch check` | No findings |

The APK was built in a worktree with no `jniLibs/`, so it carries no
core library and is not one to install; it proves the Kotlin compiles
against the pinned SDK and the app's minimum SDK.

### Handset check, for the maintainer

On a handset with Android 13 or later and SwiftKey (F111 used a Galaxy
S23). Build per `doc/toolbox.md`: the `cargo ndk` row into `jniLibs/`,
then `fvm flutter build apk --debug` (or `--release`), then install.

| # | step | what it should show |
|---|---|---|
| 1 | Account → Recovery kit → `Copy and close` | the system's copy preview (bottom left) shows the clip hidden — dots or "Content hidden", not the kit |
| 2 | another app's text field, SwiftKey up | record: does SwiftKey offer the kit as a paste suggestion? does its clipboard panel list it? The app cannot force either; a "yes" is a finding for the doc, not a failure of the change |
| 3 | long-press in that field → Paste | the whole kit arrives: four lines, key and code intact. If nothing arrives, `adb logcat -s flutter` shows `The kit was not copied: MissingPluginException` (handler not registered) or `PlatformException` |
| 4 | Samsung Keyboard's clipboard panel (or Samsung's clipboard history) | record whether it lists the kit, and if so whether hidden |
| 5 | open the kit again, long-press a line, toolbar `Copy` | the toolbar closes and the selection collapses; the dialog stays; repeat 1-4 for the line copied. `Select all` and `Share` still appear and work as before |
| 6 | if Gboard is installed: repeat 2 with it | for comparison |

The result goes into the trap section of `mobile/doc/architecture/auth.md`,
replacing "that check has not been run yet".

## Documentation

Updated: `mobile/doc/architecture/auth.md` (trap section, bound to the
dialog and `sensitive_clipboard.dart`), the auth slice listing, the
architecture index's `MainActivity` line. Left alone: `doc/security.md`
(it does not mention the clipboard), ADR-0019 (accepts keys in
clipboards; this narrows the cost, it does not change the decision),
the "One pop, ever" section (still true: the clipboard, then the save).

## Follow-up

- The handset check above.
- B219 (filed already) covers the same mark for a revealed passphrase
  or recovery code in `secret_field.dart`; `copySensitive` and its
  channel are there to reuse. The Kotlin label "Recovery kit" would
  then need to say less.

Noticed: none.

# Noticed
- No test covers the log line a refused toolbar or shortcut copy writes; it logs only the type, like the button (reviewer, nit).
- No test checks that toolbar items other than Copy and Select all survive; Share and the text actions pass through unchanged by reading (reviewer, nit).
- _copyFromToolbar skips bringIntoView and clipboardStatus.update, which do not matter for a read-only field (reviewer, nit).
- The auth.md trap says "a fixed word"; the label is two words (reviewer, nit).
- Handset steps, from the reviewer: step 1 should say what to record if One UI shows no copy preview; step 3's "if nothing arrives" is really "the older clipboard content comes back"; step 5's long-press selects a word and "repeat 1-4" means the observations; no step covers the keyboard shortcut (needs a hardware keyboard or DeX).

Tip after the lead's rebase onto 26e11664: `4a1dca4d` (the same change as aecfdfa0).
