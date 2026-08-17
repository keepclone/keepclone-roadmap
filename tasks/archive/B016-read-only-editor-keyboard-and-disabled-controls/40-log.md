# Execution log — B016

## 2026-08-15 — start

`ready → in-progress`, on branch
`fix/B016-read-only-editor-keyboard-and-disabled-controls`, cut from local
`main`.

No dependencies to check (`depends_on: []`).

Two directories on the board claim the id `B016`:
`B016-read-only-editor-keyboard-and-disabled-controls` (this one, `ready`)
and `B016-wrap-the-title-and-move-on-to-the-body` (`backlog`). Only this one
was touched. The collision is real and needs a human decision about which
keeps the id; it is in `50-result.md` under follow-up.

The plan's two package claims were re-checked against
`appflowy_editor-6.2.0` in the pub cache rather than taken on trust:

- `_buildServices` (`editor.dart:314-357`) wraps the document in
  `KeyboardServiceWidget` only when `disableKeyboardService` is false, and
  builds `SelectionServiceWidget` and `ScrollServiceWidget` outside that
  branch — so dropping the keyboard service leaves selection and scrolling
  untouched, which is what the copyable-note criterion rests on.
- Every reference to the service in the package goes through
  `editorState.service.keyboardService?` (grepped across `lib/src`), so its
  absence cannot throw. `_dropKeyboardConnection` on this screen already
  guards the same way.

## Implementation

`SayWhyDisabled` as planned. `TrashActions` gained `onDisabledTap`, and the
bar wraps add, colour and formatting in it while leaving the more button
alone; `_PinAndArchive` gained a nullable callback, non-null only when
`trashedAt != null`.

`disableKeyboardService: readOnly && _hasASoftKeyboard` on the editor, with
`_hasASoftKeyboard` a file-level getter over `defaultTargetPlatform`. That
needed an explicit `import 'package:flutter/foundation.dart'`:
`package:flutter/material.dart` re-exports `TargetPlatform` but not
`defaultTargetPlatform`, and the analyzer's error names only the identifier.

## Two findings the plan did not have

**A test host reports `TargetPlatform.android`, on Linux as much as
anywhere.** `defaultTargetPlatform` checks for `FLUTTER_TEST` in the
environment and answers Android whatever the OS is. So the plan's third
keyboard assertion — "false on a trashed note without the override" — is not
what the host produces: without an override a trashed note *does* disable the
service, and it is right to. Replaced with the assertion that was meant:
`TargetPlatformVariant.desktop()`, where the service stays.

**`debugDefaultTargetPlatformOverride` cannot be set from a test body.** The
binding asserts foundation's debug variables are unset the moment the body
returns, which is before any `addTearDown` callback runs — so the first
attempt failed with "The value of a foundation debug variable was changed by
the test". `TargetPlatformVariant` sets and restores it around
`binding.runTest` instead, and works; verified with a throwaway test before
committing to it. `testWithHarness` now forwards a `variant`, which is the
one change outside this task's files and the reason for it.

Tests as planned otherwise: one per disabled control, restore from a
control's notice, the more button still opening its sheet, a live note's
colour button still opening the palette, a frozen note silent from body and
controls, and the editor's flag on each platform. The comment on `is tapped
without asking for a keyboard` — which recorded the bug rather than the
behaviour — is replaced.

`fvm flutter analyze` clean. `fvm flutter test`: 921 passing, no failures.

## The device check

Emulator `emulator-5554` (Android 16, API 36), against the backend already
running on `:8080`. Driven by a scratch script over
`tool/golden_path_check.py`'s primitives — enrol, create, delete to the trash
— then the trashed note walked by hand. Keyboard state read as `mInputShown`
out of `dumpsys input_method`, the same signal that file uses.

**Walked twice, once with the three `lib/` files stashed**, because no test
on this host can fail for the keyboard half.

| | before (fix parked) | after |
| --- | --- | --- |
| keyboard after a tap in the body | **up** | down |
| keyboard after a long press | **up** | down |
| notice after a tap in the body | shown | shown |
| pin | **silent** | notice |
| archive | **silent** | notice |
| add | **silent** | notice |
| colour | **silent** | notice |
| formatting | **silent** | notice |
| more | sheet opened, silent | sheet opened, silent |
| restore from a control's notice | — | stayed in the editor, note editable |

That is the report reproduced exactly, and cleared.

**Selection survives.** A long press on the body of the trashed note
highlights the word under it — screenshotted — with the keyboard down and the
notice up. What does *not* appear is a context menu, on either build: AppFlowy's
mobile selection service offers handles and a magnifier and no menu, so there
is nothing here the change took away.

**A read-only `TextField` publishes no `EditText`.** It comes out of
`uiautomator dump` as a plain `View` carrying its text, so
`golden_path_check.editor_is_open` — which waits for an editable field —
returns false on a trashed note. The scratch script uses its own predicate.
Worth knowing before anyone extends that file to the trash; it is not a
change to it, so nothing was edited there.

## Documentation

`editor-screen.md` — the "still raises a keyboard" bullet becomes a section
on the lever and why it is spent per platform; the bar paragraph gains what a
greyed control does in the trash. `trash.md` — the tap-notice paragraph now
covers the controls, and says why the two halves are wired differently.
`things-that-bit-us.md` — two entries: `editable: false` does not stop the
IME, and a test host reports Android. `testing.md` — one line, that
`testWithHarness` forwards a `variant` and why a test would need one.

`in-progress → review`.
