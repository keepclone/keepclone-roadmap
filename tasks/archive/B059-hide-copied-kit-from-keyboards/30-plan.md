# B059 plan: mark every copy of the recovery kit as sensitive

Read at `3d04d23a`. The work is one Kotlin file, one Dart file, the
kit dialog, its tests and one doc section. No core change, no
dependency.

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | **No new dependency.** A method channel of the app's own: a small Kotlin handler registered from `MainActivity`, and one Dart function over it | About ten lines of Kotlin. `sensitive_clipboard` (GitHub; says it exists "until Flutter's official package allows" it) buys those ten lines and costs a third-party plugin's Gradle project, its update cadence and a supply-chain entry for a secret-handling path. `super_clipboard` is a large native extension for many formats and does not clearly expose the flag. Flutter's `Clipboard` has no flag in the pinned SDK | (b) `sensitive_clipboard`: no Kotlin of ours, a dependency to watch |
| V2 | **Every copy path in the kit dialog is marked**: `Copy and close`, the selection toolbar's Copy, and a keyboard's copy shortcut | Leaving the toolbar's Copy plain keeps the exact leak the task is about one long-press away — F111's D2 argued the toolbar reaches the same clipboard as the button. Both hooks are public: `SelectableText.contextMenuBuilder`, and `CopySelectionTextIntent`, which `EditableText` registers as overridable from an ancestor `Actions` | (b) the button only: smaller, and the toolbar still leaks. (c) make the kit non-selectable: reopens F111's D2-B |
| V3 | **The mark is set on every Android version**, not only 13 and later | Android's guidance says all apps set it regardless of target level; it costs nothing where nothing reads it, and a keyboard on an older Android may read it. `ClipDescription.setExtras` is within the app's minimum SDK (`flutter.minSdkVersion`, `mobile/android/app/build.gradle.kts`) | (b) only on 13+: a version branch for no gain. The original criterion "below 13 the copy is unchanged" is replaced by "the copy works on every version" |
| V4 | **The outcome is the mark; the handset check records what each keyboard does with it.** The goal no longer promises "not offered back" | Whether SwiftKey or Samsung's clipboard honour the mark is theirs to decide; the app cannot make a keyboard obey. A criterion the app cannot meet is a wish | (b) keep "a by-hand check confirms no paste chip": the task can fail for a reason no code here can fix |
| V5 | **A refused copy still closes the dialog and records the kit saved, as today**, and now writes one warning naming the error's type, never its text or the kit | F111 decided a refused clipboard is no reason to keep the kit on screen; unchanged. The log line is new because the channel is the app's own: an unregistered handler (`MissingPluginException`) would otherwise be invisible | (b) stay open and say the copy failed: a visible change F111 decided against |
| V6 | **No fallback to `Clipboard.setData`** when the sensitive channel fails | A fallback would put the kit on the clipboard unmarked without anyone knowing — the leak this task removes | (b) fall back: the copy always lands, sometimes unmarked |
| V7 | **No automatic clearing of the clipboard** after a delay | Clearing does not remove an entry a history app has already kept, and it needs the app alive after the dialog has gone. Password managers clear because they copy many times a day; the kit is copied rarely, on purpose, to be pasted | (b) clear after N seconds if the clip is still ours: a timer in Kotlin, a sentence, a new behaviour to test |
| V8 | The clip's **label is a fixed word with no secret in it** (e.g. "Recovery kit"); the Kotlin never logs or reports the text | A label is shown by some clipboard UIs even when the content is hidden | — |
| V9 | The Dart function lives in **`lib/auth/`**, not a shared place | Only the kit copies a secret. T063 is building a `shared` slice; if a second caller appears, the file moves then | (b) put it in T063's `shared` slice now: an edge for one caller |

## Analysis

```yaml
the copy today (recovery_kit_dialog.dart, 3d04d23a):
  _saveIt(copyFirst: true)  :122-148
    :132  Clipboard.setData(ClipboardData(text: kit))
    :133-136  on Object: swallowed, with a comment saying why
    then markRecoveryKitSaved, then one pop (the "One pop, ever" trap)
  the kit:  SelectableText at :209-214, default contextMenuBuilder
  callers:  show_recovery_kit.dart:40, offer_recovery_kit.dart:106,
            devices_screen.dart:153 (the newDevice purpose) - all one
            widget, so one change covers the three

flutter, the SDK pinned in mobile/.fvmrc:
  services/clipboard.dart  Clipboard.setData sends {'text'} only over
    SystemChannels.platform; no flag, no extras
  engine PlatformPlugin.java setClipboardData:
    ClipData.newPlainText("text label?", text); setPrimaryClip - no extras
  widgets/editable_text.dart
    copySelection (:2750)  Clipboard.setData, then on Android collapses
      the selection and hides the toolbar
    contextMenuButtonItems (:3165)  the toolbar's Copy calls
      copySelection directly - not through an Intent
    CopySelectionTextIntent (:5670)  wrapped in _makeOverridable, so an
      ancestor Actions can replace the keyboard shortcut's copy
  material/selectable_text.dart  contextMenuBuilder (:444) is public
  widgets/sensitive_content.dart  SensitiveContent: screen-share
    sensitivity (Android 15+), not the clipboard - U013's subject

android:
  ClipDescription.setExtras(PersistableBundle)  API 24
  ClipDescription.EXTRA_IS_SENSITIVE  API 33; its value is the key
    "android.content.extra.IS_SENSITIVE", which Android's docs give for
    builds below 33
  the app's SDK levels: flutter.minSdkVersion / compileSdkVersion /
    targetSdkVersion in mobile/android/app/build.gradle.kts, which take
    the values of the Flutter SDK pinned in mobile/.fvmrc. The minimum
    covers setExtras; the compile SDK has EXTRA_IS_SENSITIVE
  R8 is off for release (build.gradle.kts), so a Kotlin class reached
    only from a channel is not stripped

keyboard learning (asked of the brief, and why it is not this task's):
  EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING, which Flutter sets from
  TextField.enableIMEPersonalizedLearning, is a property of the field
  being typed into. The kit dialog has no text field; the field the kit
  is pasted into belongs to whatever app receives it. The app's own
  secret fields already set it (secret_field.dart; auth.md's table)

the shell's Android code today:
  MainActivity.kt  onCreate loads the core and hands the TLS verifier a
  context. No method channel exists anywhere in lib/ yet; this is the
  first one the app defines

the tests today (test/auth/account_screen_test.dart):
  :176-186  "is recorded as saved when it is copied out"
  :202-246  the pop-once tests hold the copy open through _clipboardOf
  :346-364  _clipboardOf mocks SystemChannels.platform 'Clipboard.setData'

the doc:  mobile/doc/architecture/auth.md:111-118, the bullet saying
  Clipboard.setData carries no flag and why the kit has a copy button
```

## Implementation Strategy

Kotlin: one handler for one method on one channel. It builds the clip
with a fixed label, puts the sensitive extra on its description, and
sets it as the primary clip. It answers success, or an error whose
code and message say what failed and carry no text. `MainActivity`
registers it in `configureFlutterEngine`. Its own file, so
`MainActivity` stays the place that loads the core.

Dart: one function in `lib/auth/` that sends the text over that
channel. The dialog calls it in place of `Clipboard.setData`. Its
`catch` keeps closing (V5) and logs the error's type through a named
`Logger`.

The dialog's other two copy paths call the same function:

- the toolbar: a `contextMenuBuilder` on the `SelectableText` that
  takes `editableTextState.contextMenuButtonItems` and replaces the
  Copy item's action with one that copies the selected text through the
  function, then hides the toolbar. Every other item is left as Flutter
  builds it.
- the keyboard shortcut: an `Actions` above the `SelectableText`
  mapping `CopySelectionTextIntent` to the same copy.

Neither of those two records the kit saved or closes the dialog; they
copy a selection, as today.

Rejected on the way:

- overriding the engine's `PlatformPlugin` so that every app clip is
  marked: its `setClipboardData` is private, and marking the editor's
  "copy what you typed" (`say_why_disabled.dart`) sensitive is wrong;
- a plugin (V1);
- a Dart class injected through the widget tree: the channel itself is
  the seam tests already fake for `Clipboard`, and the dialog is shown
  from three places that would each have to pass it.

## Files to Modify

```yaml
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/SensitiveClipboard.kt (new):
  the channel's handler: the clip, the extra, the error without text
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/MainActivity.kt:
  configureFlutterEngine registers the handler; onCreate unchanged
mobile/lib/auth/sensitive_clipboard.dart (new):
  the channel's name and the one function; its doc says what it
  expects, returns and throws, and what the mark does not stop
mobile/lib/auth/recovery_kit_dialog.dart:
  _saveIt's copy; the SelectableText's contextMenuBuilder and the
  Actions over it; a Logger for the refused copy
mobile/test/auth/account_screen_test.dart:
  _clipboardOf answers the new channel and also records anything sent
  to Clipboard.setData; the copy tests and the two pop-once tests use
  it; the new claims below
mobile/doc/architecture/auth.md:
  the bullet at :111-118 becomes a trap section (below)
mobile/doc/slices/auth/auth.md:
  the lib/auth/ listing gains sensitive_clipboard.dart
mobile/doc/architecture.md:
  the android/…/MainActivity.kt line names the channel it registers
```

The trap section, on `auth.md`, beside the secret-field table: a
heading stating the claim — Flutter's clipboard cannot mark a copy
sensitive — a `trap:` block binding `recovery_kit_dialog.dart` and
`sensitive_clipboard.dart`, then the prose: what marks the kit's copy;
that the toolbar and the shortcut are routed too; what the mark does
(the system preview on 13+, any keyboard or history that reads it) and
does not do (a keyboard that ignores it, a history that already kept an
earlier plain copy, a paste into another app); and what the handset
showed. The reason the kit keeps a copy button stays.

## Task Checklist

1. Check the assumptions under Definition of done; a broken one is a
   line in `40-log.md`.
2. The Kotlin handler and its registration.
3. The Dart function.
4. The dialog: the button's copy, the refused copy's log line.
5. The dialog: the toolbar's Copy and the keyboard shortcut.
6. The tests. Claims each must carry, each seen able to fail:
   - `Copy and close` sends the whole kit over the new channel, and
     nothing reaches `Clipboard.setData`;
   - the toolbar's Copy sends the selected text over the new channel,
     and nothing reaches `Clipboard.setData`;
   - the keyboard's copy shortcut does the same;
   - neither toolbar nor shortcut copy records the kit saved or closes
     the dialog;
   - a copy the channel refuses still records saved and leaves once,
     and the log line it writes holds no part of the kit;
   - the existing pop-once tests hold with the copy held open on the
     new channel.
7. `fvm flutter build apk --debug` (or `--release`), so the Kotlin is
   compiled at least once.
8. The docs: auth.md's trap section, the slice listing, the
   architecture index line.
9. The handset check below, or hand it to the lead with these steps;
   its result goes into auth.md's section and `50-result.md`.

## Boundaries

- **Do not change `_saveIt`'s order or its one-pop guard.** The
  clipboard, then `markRecoveryKitSaved`, then one pop if the route is
  current; `_leaving` set before the first await (`auth.md`, "One pop,
  ever").
- **Do not change what a refused copy does for the person** (V5): the
  dialog closes and the kit is recorded saved.
- **Do not fall back to `Clipboard.setData`** anywhere in the dialog
  (V6).
- **Leave every other toolbar item as Flutter builds it** — Select
  all, Share, and the rest. Share is a deliberate hand-off to an app
  the person picks, not the clipboard.
- **Do not touch `say_why_disabled.dart`'s copy.** What a person typed
  into a note is not a secret, and marking it would hide it from their
  own keyboard's paste.
- **Do not touch `secret_field.dart`.** Its reveal toggle gives the
  field a copy action too; that is a typed secret, not the kit, and is
  outside this task (named in the lead's report as a finding).
- **No screenshot or Recents protection** (`FLAG_SECURE`,
  `SensitiveContent`): that is `U013`'s decision.
- **No layout change to the dialog**: scrolling it at a large font is
  `B058`'s.
- **No pubspec change**, and nothing under `packages/keepclone_core/`,
  `core/` or `frontend/`.
- **No text, label or error from the Kotlin side carries the kit**, and
  no log line on either side does (`mobile/CLAUDE.md`, Logging).

## Definition of done

Product checks:

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile && fvm flutter build apk --debug
cairn arch check
```

By hand, on a handset with Android 13 or later and SwiftKey (F111 used
a Galaxy S23); not in any test task, so it runs here or goes to the
lead:

1. Build an APK of the branch (`doc/toolbox.md`, the `flutter build
   apk` rows; the core's library must be in `jniLibs/` first, the
   `cargo ndk` row) and install it.
2. Account → Recovery kit → `Copy and close`. Record what the system's
   copy preview shows.
3. In another app's text field with SwiftKey: record whether a paste
   suggestion shows the kit, and whether SwiftKey's clipboard panel
   lists it. Then paste by long-press → Paste and confirm the kit
   arrives whole.
4. Record whether Samsung's clipboard history (Samsung Keyboard's
   clipboard panel) lists it.
5. Open the kit again, long-press, select a line, toolbar Copy; repeat
   3 and 4.
6. If Gboard is installed, repeat 3 with it, for comparison.

Assumptions about the tree, to check before the first edit:

- `Clipboard.setData` appears in `lib/auth/` only at
  `recovery_kit_dialog.dart:132`.
- No `MethodChannel` is defined anywhere under `mobile/lib/`, and
  `MainActivity.kt` has no `configureFlutterEngine`.
- `mobile/android/app/src/test/` does not exist; the Kotlin is proven
  by the APK build and the handset, not a JVM test.
- The kit copy tests live in `test/auth/account_screen_test.dart` and
  nowhere else under `test/`.
- `B058` may have landed first and moved the `SelectableText` into a
  scrolling body or a widget class of its own; the change goes onto the
  `SelectableText` wherever it now is.

## Shared with tasks in flight

```yaml
B058 (being prepared; v2.1 order: B058 then B059):
  shared: mobile/lib/auth/recovery_kit_dialog.dart (build(): B058 makes
    the content scroll; B059 adds contextMenuBuilder and Actions on the
    SelectableText), and possibly a kit-dialog test file
  order:  B058 first, as the milestone orders them. B059's change is
    two parameters and a wrapper on whatever SelectableText B058
    leaves; the reverse rebase would move B059's wrapper through
    B058's restructure. B059 keeps its tests in account_screen_test.dart
    so it creates no test file B058 might also create
T063 (being prepared):
  shared: mobile/doc/slices/auth/auth.md (the lib/auth/ listing; T063
    edits the widgets/ line about the yes-or-no question), and
    mobile/doc/architecture/auth.md (T063 near "Making an account asks
    first"; B059 at the secret-field section) - different paragraphs
  order:  independent; the second to land rebases one listing line
T069 (backlog): names MainActivity.kt for the launch theme; if it is
  started, the two edits are different members of the class
U013 (backlog): if it decides for FLAG_SECURE, its platform call can
  use the channel and registration shape this task introduces
```

## Risks

- **SwiftKey or Samsung's clipboard ignores the mark.** Android leaves
  honouring it to each keyboard and history app, and one Bitwarden
  user reports Samsung's keyboard keeping everything. The handset check
  shows it. If so, the doc says so plainly, and whether the copy button
  should go (F111's D2-B) is a question for the maintainer, not a
  change in this task.
- **An entry kept before this lands stays kept.** A history app that
  stored the plain kit earlier still has it; nothing the app can do
  removes it. The doc says so.
- **The handler is not registered in some engine path** (a cached or
  second engine): the channel answers `MissingPluginException`, the
  dialog closes with nothing copied. The log line shows it; the
  handset's paste in step 3 shows it.
- **The custom toolbar drops an item or the selection handles.**
  Shows as a missing item or a toolbar that stays open after Copy; the
  toolbar test and step 5 show it.
- **Android lint flags the API-33 constant** if the executor uses
  `ClipDescription.EXTRA_IS_SENSITIVE` without a version guard; the
  documented key string avoids it. Shows in the APK build's lint
  output.
