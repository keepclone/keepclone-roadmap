# Plan — B016

# Analysis

## 1. Why the keyboard comes up, and the one lever that stops it

`editable: false` stops edits, not the IME. The chain is:

- `editor.dart:322-334` builds `KeyboardServiceWidget` unless
  `disableKeyboardService` is set.
- `KeyboardServiceWidgetState` listens to `editorState.selectionNotifier`
  and, on any non-null selection, calls `_attachTextInputService`
  (`keyboard_service_widget.dart:201-231`). It never asks
  `editorState.editable`.
- `NonDeltaTextInputService.attach` ends in `..setEditingState(value)..show()`
  (`non_delta_input_service.dart:67-97`). `show()` is the keyboard.

A read-only editor still resolves a tap into a selection — that is what makes
it copyable — so the attach runs and the keyboard opens.

Three routes were considered against the package sources at the pinned 6.2.0:

| Route | Verdict |
| --- | --- |
| `AppFlowyKeyboardServiceInterceptor` | **No.** It intercepts IME deltas only — insert, delete, replace, non-text (`keyboard_service.dart:63-95`). The attach is not interceptable. |
| A `SelectionGestureInterceptor` with `canTap: false` | **No.** The mobile selection service keeps the interceptor list and never consults `canTap` — the finding `B013` is built on — and on desktop it would take selection with it. |
| Close the connection after it opens | **No.** `closeKeyboard()` is `TextInput.clearClient`, which is what `B013` uses to make the *next* attach succeed. It is not `TextInput.hide`, so it is the wrong tool and would race the attach in the same frame. |
| `disableKeyboardService: true` | **Yes**, with a platform gate. |

The service is optional by construction: every reference to it in the package
goes through `editorState.service.keyboardService?` (verified across the
package), so its absence cannot throw. What its absence costs is the `Focus`
node and `_onKeyEvent`, and with them `commandShortcutEvents` — copy and
select-all from a hardware keyboard.

That cost decides the gate:

- **Desktop and web keep the service.** Ctrl/Cmd+C on a read-only note is the
  copy path there, and the screen promises the note stays "selectable and
  copyable" (`note_editor_screen.dart:215-217`). There is no soft keyboard to
  raise, so nothing is lost by keeping it.
- **Android and iOS drop it.** AppFlowy's mobile copy affordance is
  `MobileToolbarV2`, which this screen does not build; the mobile selection
  service offers handles and a magnifier and no context menu. So on a touch
  platform the service carries nothing this app uses — only the keyboard.

Ask `defaultTargetPlatform`. `PlatformExtension` resolves through
`universal_platform` to `dart:io` and would make the decision untestable
(`things-that-bit-us.md`, "A test host cannot fail for that").

## 2. Why the disabled controls are silent

`_TapNotice` (`note_editor_screen.dart:561-600`) wraps the `Padding` around
the editor and nothing else. Pin and archive are in the `AppBar`'s actions;
add, colour and formatting are in the `bottomNavigationBar`. Both are outside
it, and a disabled `IconButton` has `onPressed: null`, so the tap dies where
it lands.

A disabled `IconButton` registers no gesture recognisers — `InkResponse`
passes null callbacks through to its `GestureDetector` when not enabled — so
unlike the body there is no arena to lose. A
`GestureDetector(behavior: HitTestBehavior.opaque)` around the control is
therefore both safe and surer than a `Listener`: opaque hit-testing catches
the tap over the button's padding too.

## 3. Which controls, and when

Only in the trash, which is `trashedAt != null` — the same condition
`_TapNotice` already uses, so one fact drives every notice on the screen.

| Control | Trashed | Frozen | Live |
| --- | --- | --- | --- |
| Pin, archive | disabled → answers | disabled, silent | live |
| Add, colour | disabled → answers | live | live |
| Formatting | disabled → answers | disabled, silent | live |
| Undo, redo | hidden | hidden | live |
| More | live, and stays so | live | live |

A frozen note says it once, in `_AttentionStrip`, and offers no `Restore` to
follow — [ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md)
§"What the user sees" asks that a frozen record be shown read-only and say
whose version it is, which that strip already does. Nothing here contradicts
it. (Scope confirmed with the user, 2026-08-15.)

# Implementation Strategy

**One small widget, used three ways.** Add
`widgets/say_why_disabled.dart` — `SayWhyDisabled({VoidCallback? onTap,
required Widget child})` which returns `child` unchanged when `onTap` is
null, and otherwise wraps it in
`GestureDetector(behavior: HitTestBehavior.opaque, excludeFromSemantics:
true, onTap: onTap)`. `excludeFromSemantics` because the control is
disabled and must keep saying so; the notice is a courtesy, not an action to
advertise. Its docstring carries the reasoning from Analysis §2.

**The callback is the screen's.** `_sayItCannotBeEdited` already exists and
already replaces the current notice rather than queueing behind it. Pass it
down as a nullable callback that is non-null exactly when the note is
trashed, so "trashed" and "here is what to say" cannot travel separately:

- `_PinAndArchive` takes it and wraps each of its two buttons.
- `EditorBottomBar` takes it **on `TrashActions`**, not as a second
  parameter — that class exists so trashed-ness and its consequences arrive
  as one object (`editor_bottom_bar.dart:10-27`). The bar wraps
  `_AddToNoteButton`, `_ColourButton` and `_MarkupButton` with
  `trash?.onDisabledTap`, and leaves `_MoreButton` alone.

**The keyboard is one expression plus one helper.** In
`note_editor_screen.dart`, a file-level

```dart
bool get _hasASoftKeyboard =>
    defaultTargetPlatform == TargetPlatform.android ||
    defaultTargetPlatform == TargetPlatform.iOS;
```

and `disableKeyboardService: readOnly && _hasASoftKeyboard` on the
`AppFlowyEditor`, with a comment giving the reason, not the mechanism.

# Files to Modify

- `frontend/lib/notes/presentation/note_editor/widgets/say_why_disabled.dart`
  — new.
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  the editor's new flag and the helper; `_PinAndArchive` gains the callback;
  `_bottomStrip` passes it on `TrashActions`; the class docstring gains a
  line saying the disabled controls answer in the trash.
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart`
  — `TrashActions.onDisabledTap`, and the three leading controls wrapped.
- `frontend/test/notes/note_editor_screen_test.dart` — new tests; the comment
  on `is tapped without asking for a keyboard` (:1105-1107) no longer
  describes the truth and is replaced by the assertion below.
- `frontend/doc/architecture/editor-screen.md` — the "**A read-only note
  still raises a keyboard on tap**" bullet (:144-149) becomes the fixed
  statement, and its "Two consequences, both accepted" lead-in drops to one;
  the "**Read-only reaches the bar too**" paragraph (~:265) gains what a
  disabled control does in the trash.
- `frontend/doc/architecture/trash.md` — the tap-notice paragraph (:62-71)
  covers the controls, not only the title and body.
- `frontend/doc/architecture/things-that-bit-us.md` — one entry: `editable:
  false` does not stop the IME, `disableKeyboardService` is the only lever,
  and it carries the hardware shortcuts with it, which is why the decision is
  per platform.

# Task Checklist

1. Add `SayWhyDisabled` with its docstring.
2. Wrap pin and archive; pass the callback from the screen only when
   `trashedAt != null`.
3. Add `onDisabledTap` to `TrashActions`; wrap add, colour and formatting;
   leave the more button.
4. Add the platform helper and `disableKeyboardService` to the editor.
5. Tests, in the existing trash group (`openATrashedNote` is there):
   - one generated test per control — `Pin`, `Archive`, `Add`, `Colour`,
     `Formatting` — tapping it on a trashed note shows the notice;
   - restoring from a control's notice keeps the user on the screen and
     clears `trashedAt`, as the body's already does;
   - a live note: tapping `Colour` opens the palette sheet and shows no
     notice;
   - a frozen note (`holdTheNotesRow(..., OutboxHold.needsANewerWriter)`,
     the hold the read-only test at :386 uses): tapping `Pin` and
     `Formatting` shows no notice and writes nothing;
   - the editor's `disableKeyboardService` is true on a trashed note and on
     a frozen one under `TargetPlatformVariant.only(TargetPlatform.android)`,
     false on a live note there, and false on a trashed note under
     `TargetPlatformVariant.desktop()`.

     Corrected during execution. A test host reports
     `TargetPlatform.android` whatever it runs on
     (`defaultTargetPlatform` checks for `FLUTTER_TEST`), so "false without
     an override" was never the desktop case — it was the mobile one. And
     the override has to come from a variant rather than an assignment: the
     binding asserts foundation's debug variables are unset the moment the
     test body returns, before any `addTearDown` runs. `testWithHarness`
     forwards a `variant` for that.
6. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.
7. Documentation, per Files to Modify.
8. Device check: open a trashed note, tap the body, no keyboard; tap a
   greyed control, the notice appears. Record it in `50-result.md`.

# Risks

- **The device check is the only proof of the keyboard half.** A test host
  builds the desktop selection service, so the tests assert flags and not
  behaviour. Do not let a green suite stand in for the check.
- **A note frozen *while* the keyboard is up keeps it up.** Nothing closes
  the connection on that transition today, and dropping the keyboard service
  in the same rebuild does not close it either. Behaviour is unchanged, and
  changing it is not this task.
- **Mobile web loses Ctrl+C on a read-only note**, since
  `defaultTargetPlatform` reports Android or iOS there. Accepted: a browser
  on a phone is a soft-keyboard platform, and special-casing `kIsWeb` would
  bring the keyboard back on the target that reported the bug's cousin.
- **`tester.tap` on a disabled control** only works because the wrapper
  hit-tests opaquely. If a test fails to find a hit target, the wrapper is
  missing or is inside the button rather than around it.
