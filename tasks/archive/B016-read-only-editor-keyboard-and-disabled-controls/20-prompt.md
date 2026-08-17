# Execution prompt — B016

Read `10-description.md` and `30-plan.md` first. The route is settled; do
not re-derive it from the package sources.

Two defects in the note editor's read-only mode, one task:

1. A read-only note raises the soft keyboard when its body is tapped.
2. The controls the trash disables answer a tap with nothing at all.

## What to build

**Keep the keyboard down.** Pass `disableKeyboardService: readOnly && <a
platform with a soft keyboard>` to the `AppFlowyEditor` in
`note_editor_screen.dart`. Ask `defaultTargetPlatform`, never
`PlatformExtension` — the latter resolves through `dart:io` and is not
overridable in a test (`frontend/doc/architecture/things-that-bit-us.md`).
The service has to stay on desktop and web, where it carries the copy and
select-all shortcuts; on Android and iOS it carries nothing this app builds.
`30-plan.md` §1 has the whole argument.

**Let the disabled controls answer.** Route a tap on pin, archive, add,
colour and formatting to the screen's existing `_sayItCannotBeEdited`, but
only while the note is in the trash. Wrap each disabled control in one small
widget that passes its child through untouched when there is nothing to say
— the shape `_TapNotice` already uses. A frozen note stays silent by design;
its attention strip already says why and offers no `Restore` to follow.

## Rules

- Scope is these two defects. Do not touch the more button, the label chips,
  semantics labels (`B012` owns those), or the notice's wording.
- The controls stay visibly disabled. This gives them a voice, not a job.
- One notice at a time: reuse `_sayItCannotBeEdited`, which already removes
  the current snackbar before showing its own.
- `fvm flutter analyze` clean, `fvm dart format .`, and
  `fvm flutter test` green before you are done.

## Verifying

The keyboard half cannot be proven from `fvm flutter test`: a test host
always builds AppFlowy's desktop selection service. Assert what this repo
owns — the flags on the built widgets — and check the real behaviour once on
a device or emulator (open a trashed note, tap the body, no keyboard). Say
in `50-result.md` which of the two you did.

## Documentation

`frontend/doc/architecture/editor-screen.md` currently records this bug as
accepted behaviour ("A read-only note still raises a keyboard on tap"). That
paragraph, `trash.md`'s tap-notice paragraph, and a new
`things-that-bit-us.md` entry are part of the change, not a follow-up.
`30-plan.md` §4 lists them.
