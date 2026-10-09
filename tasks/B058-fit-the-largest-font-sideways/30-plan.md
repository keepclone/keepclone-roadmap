# B058 — plan

## Open to veto

Defaults taken in preparation, under a lead, without the maintainer.

| # | Default | Why | The other way |
| --- | --- | --- | --- |
| V1 | Every auth dialog is `AlertDialog(scrollable: true)`: title and words scroll, the buttons stay fixed below. **Except the rename dialog** (lead, 2026-10-09): its buttons scroll with its field, so the field is seen first and Save is reached by scrolling or the keyboard's action | Android's own `AlertDialog` has this shape (a scrolling body over a fixed button bar), so Keep's confirmations do too; `confirmStep` already does it. The exception: Risk 2 came true — beside Gboard sideways, fixed buttons left the title and field about 30 dp, less than the field's one line | The whole dialog, buttons too, in one scroll; or a full-screen dialog when sideways |
| V2 | The kit keeps its place under the words; the dialog does not open scrolled to it | Same order upright and sideways; nothing changes upright | Put the kit box first, or open scrolled to the kit |
| V3 | A label names the field in a few words and the rest goes into helper text that wraps: "Recovery code" with helper "Your passphrase works here too. Leave empty when creating a new account."; "Current passphrase" on the passphrase screen; "Repeat passphrase" for "Repeat the new passphrase" (lead, 2026-10-09: cut at 2.0 both ways) | Flutter draws a label on one line and reserves one line's height, so a wrapped label overlaps the field; Material's Android text field also keeps its label to one line and wraps its helper; the passphrase screen already says "The recovery code works here too" in its helper | Keep the long labels and float them always (scaled to 0.75: a third more room, still cut upright); a label as a `Text` above the field (a second look, and the field loses its spoken name) |
| V4 | Hints (`kc_…`, `XXXX-XXXX-…`, `http://192.168.1.10:8080`) stay one line and may be cut at 2.0 | An example cut short still shows its shape; Flutter keeps a field as tall as its hint (`maintainHintSize`), so a hint that wraps makes the field a line taller for good, a line the keyboard leaves few of sideways | Let the hints wrap, and the fields grow |
| V5 | The passphrase screen's label and the four other auth dialogs are fixed here | The Goal is every auth screen; each is the same one-line fault in the same slice; `F111`'s walk did not open them | Only the three named; file the rest |
| V6 | Tests use the tree's test phone (1080 × 2400 px at 2.625) turned sideways, `TextScaler.linear(2.0)`, and a keyboard as tall as Gboard's sideways on that emulator, measured there | `B063`'s position tests use that phone; linear 2.0 is harsher than Android 14's non-linear scale for large text | The Galaxy S23's size |
| V7 | Only a control that acts (a button that sends, saves or creates) must stay out of a field's old place; a field, or its eye, moving into another field's place is accepted (lead, 2026-10-09): a stray tap there only focuses or reveals a field and sends nothing. If a focused field's scroll does bring a control that acts into a field's old place, the fix is the space under the field above it; a fix needing more (turning off Flutter's reveal, a separate sideways layout) stops and goes to the lead | Keeps the anchored column and the reveal both | — |

## Analysis

At `1b7450d6`, all under `mobile/lib/auth/`:

```yaml
recovery_kit_dialog.dart:
  build:          two AlertDialogs, neither scrollable. The kit one has a
                  Column (words, a small line for the reminder, the kit
                  box with a SelectableText); the could-not-open one a
                  Text. Actions: "Copy and close", "I have saved this"
devices_screen.dart:
  _NameADevice:   AlertDialog, not scrollable, content a TextField with
                  autofocus; Cancel / Save
connect_screen.dart:
  build:          SafeArea > SingleChildScrollView > Align(topCenter) >
                  ConstrainedBox(maxWidth 420) > Column (B063)
  _joinForm:      SecretField "API key" (hint kc_…); SecretField
                  "Recovery code or passphrase" (hint XXXX-…, helper
                  "Leave empty when creating a new account"); then
                  Connect this device, Join the account just created,
                  the restore-keys button, Create a new account instead
widgets/secret_field.dart:
  InputDecoration(labelText, hintText, helperText, suffixIcon: eye);
  no helperMaxLines
passphrase_screen.dart:
  SecretField "Current passphrase or recovery code" (helper "The
  recovery code works here too"); _remove: AlertDialog, not scrollable
offer_recovery_kit.dart:
  _AskFirst, _CouldNotBeMade: AlertDialogs, not scrollable
widgets/confirm_step.dart:
  already scrollable: true (B063)
```

Why each breaks, in Flutter at the pin (`mobile/.fvmrc`):

```yaml
AlertDialog (material/dialog.dart, build):
  not scrollable:  [title, Flexible(content), actions] in a Column; a
                   Column as content overflows (the kit: 372 px; the
                   rename field: 78 px on the S23), a Text as content is
                   clipped with no error, so a test sees nothing
  scrollable:      [Flexible(SingleChildScrollView(title + content)),
                   actions]; padding shrinks to a third at 2.0
  insets:          the dialog sits inside viewInsets + 24 px top and
                   bottom, so the keyboard takes its height directly
the keyboard:      Flutter sets IME_FLAG_NO_FULLSCREEN
                   (TextInputPlugin.java), so the landscape full-screen
                   keyboard a native app gets never appears; a Flutter
                   dialog has to fit beside a docked keyboard
labels (material/input_decorator.dart):
  labelText:       Text(..., overflow: ellipsis) with no maxLines, which
                   is one line; the decorator reserves one floating line
                   for it, so a wrapped label would overlap the input
  helperText:      maxLines: helperMaxLines, null here, with ellipsis:
                   one line, cut at 2.0 too
  why sideways:    the column is capped at 420 dp; upright at 411 dp it
                   is narrower still, so the cut shows both ways
the reveal (widgets/editable_text.dart, _scheduleShowCaretOnScreen):
  a focused field, and the keyboard opening on one, scroll the caret
  line into view plus a bottom margin (20 px, or about 35 px once a
  selection handle exists); nothing below that margin is brought up
```

So the reveal moves the column up only until the focused field's caret
line sits just above the keyboard. Every control of the join form is
below both fields, and the recovery field's helper is taller than the
margin, so the expectation is that no control comes into view above
the keyboard. That is a claim the test settles, not a fact (V7 if not).

What Keep does, where it is known: Keep's confirmations are Android's
own dialogs, whose body scrolls over a fixed button bar, which is V1.
A native text field sideways on a phone gets the full-screen keyboard
editor; Flutter turns it off, which is why this app has to fit the
dialog beside the keyboard at all.

## Implementation Strategy

1. **Dialogs (V1).** `scrollable: true` on every auth `AlertDialog`
   that lacks it: both in `recovery_kit_dialog.dart`, `_NameADevice`,
   `_AskFirst`, `_CouldNotBeMade`, the passphrase `_remove`. Nothing
   else in them changes: words, order (V2), buttons, `_leaving`.
2. **Labels (V3).** `SecretField` lets its helper wrap to as many lines
   as it needs. The two long labels become short, and the recovery
   field's helper takes the passphrase sentence. Hints stay (V4).
3. **The landscape check.** A test on the connect screen, sideways at
   2.0 with the keyboard up, holds the claim below. If it fails, V7.
4. **Docs.** `mobile/doc/architecture/auth.md` gains the two facts as
   traps on the pages' subject, and the column trap's last paragraph
   says what holds sideways.

Rejected on the way:

```yaml
a wrapping label (label: Text(softWrap)):
  the decorator lays it out but reserves one line; the second line
  overlaps the input when floated
a wider column sideways (maxWidth scaled with the font):
  fixes landscape only; upright is narrower and still cuts
SingleChildScrollView inside the content of a non-scrollable dialog:
  works for the body, but the title then stays fixed and takes height
  the keyboard has already taken; scrollable: true is the same thing
  done by the framework
a test per dialog only asserting "no overflow":
  a clipped Text raises nothing, so it would pass on today's offer
  dialog; the claim is that the last word can be reached
```

## Files to Modify

```yaml
mobile/lib/auth/recovery_kit_dialog.dart:  both AlertDialogs scrollable
mobile/lib/auth/devices_screen.dart:       _NameADevice scrollable
mobile/lib/auth/offer_recovery_kit.dart:   _AskFirst, _CouldNotBeMade
                                           scrollable
mobile/lib/auth/passphrase_screen.dart:    the "Current passphrase"
                                           label; _remove scrollable
mobile/lib/auth/connect_screen.dart:       the recovery field's label
                                           and helper
mobile/lib/auth/widgets/secret_field.dart: the helper wraps; its doc
                                           says a label is one line
mobile/test/auth/connect_screen_test.dart: the label in its finders;
                                           the sideways position test
                                           beside B063's
mobile/test/auth/passphrase_screen_test.dart: the label in its finders
mobile/test/auth/largest_font_sideways_test.dart (new):
  each dialog and the two forms at 2.0 sideways
mobile/doc/architecture/auth.md:           the traps (step 4)
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Measure Gboard's height sideways on the emulator of `_aPhone`, as
   the portrait 882 px was measured, and record it in the log.
3. Write the tests red, at 2.0 on the sideways phone:
   - the kit dialog, both purposes: no overflow; the last line of the
     kit can be scrolled into the dialog's visible area; both buttons
     are on screen and inside the screen.
   - the could-not-open kit, `_AskFirst`, `_CouldNotBeMade`, the
     passphrase removal: the last word can be scrolled into view, the
     buttons are on screen.
   - the rename dialog with the keyboard up: no overflow; the field and
     both buttons are on screen above the keyboard.
   - the join form and the passphrase screen, sideways and upright:
     no label or helper line is cut short.
   - the connect screen with the keyboard up, for each field of the
     join form, from the top of the scroll and from its end: after the
     focus settles, no tappable part of a control is where a field was
     drawn before the focus.
4. Make them green with the strategy above.
5. `B063`'s tests in `connect_screen_test.dart` and every other auth
   test pass, with only the label string changed in finders.
6. Draw the frames (below) and write their path in `40-log.md`.
7. One device frame per field of the join form, sideways at the
   largest system font, keyboard up, on the emulator or a handset.
8. `auth.md`, and the code docs on what changed.
9. The done gate.

### Frames for the maintainer

The emulator draws the real screen at the largest font, but a widget
test gives the same frames from any tree. A throwaway widget test
draws, at `TextScaler.linear(2.0)` on the sideways phone, light only
(nothing here changes a colour):

```yaml
frames:
  - the kit dialog (reminder), as it opens
  - the kit dialog scrolled to the kit
  - the rename dialog, keyboard up
  - the join form, keyboard down: labels and helper whole
  - the join form, keyboard up, the API key field focused
  - the join form, keyboard up, the recovery field focused
  - the passphrase screen with a passphrase set
out:   artifacts-<sha>/   # in the task directory; sha: the commit
                          # the frames are drawn from, short
files: one png per frame, and the scratch test beside them, all
       prefixed B058-
fonts: Roboto and MaterialIcons loaded from the pinned Flutter's
       material_fonts, as F134's scratch test did
never: a golden file, a font, or the scratch test under mobile/
```

A veto from a frame becomes a follow-up task, not a reopening.

## Boundaries

- **The connect screen's column stays anchored**: `SafeArea >
  SingleChildScrollView > Align(topCenter) > ConstrainedBox(420)`, no
  `Center`, no re-centring, no scroll the screen starts on its own.
  `B063`'s position tests keep what they assert; only the label string
  in their finders changes.
- **Flutter's reveal of a focused field stays on.** No `scrollPadding:
  EdgeInsets.zero` trick, no `ScrollPhysics` change; V7 if the claim
  fails.
- **`SecretField`'s pinned properties do not change** — obscuring,
  suggestions, autocorrect, IME learning, smart dashes and quotes,
  autofill, capitalisation (`auth.md`, "Every property of a secret
  field is pinned by hand"). Only how its helper is drawn changes.
- **The kit dialog's behaviour does not change**: `_reveal`, `_saveIt`,
  `_close`, `_leaving` and "One pop, ever", the clipboard call (that
  line is `B059`'s), what `MarkRecoveryKitSaved` is sent for, the
  words, and the order of title, words and kit (V2).
- **No dialog's words change**, and no button's. The only words that
  change are the three labels and the recovery field's helper (V3;
  the third, "Repeat passphrase", added by the lead on 2026-10-09).
- **`confirm_step.dart` is not touched**: it is already scrollable, and
  where it lives is `T063`'s.
- **Hints are not touched** (V4), nor the rename hint "Pixel 8"
  (`B064`'s).
- **No other slice.** Nothing outside `mobile/lib/auth/`,
  `mobile/test/auth/` and `auth.md`; no `lib/core/`, no
  `test/support/`, no theme change.
- `frontend/` is read, never edited.

## Definition of done

Product checks, from the repository root:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

The frames under `artifacts-<sha>/` in the task directory, and one
device frame per field of the join form.

Assumptions about the tree at `1b7450d6`:

- The auth slice's `AlertDialog`s are the seven in Analysis; only
  `confirm_step.dart`'s is scrollable.
- `SecretField` is used only by `connect_screen.dart` and
  `passphrase_screen.dart`.
- "Recovery code or passphrase" and "Current passphrase or recovery
  code" appear in `mobile/lib` once each, and in `mobile/test` only in
  `connect_screen_test.dart` and `passphrase_screen_test.dart`; no
  script under `mobile/tool/` names either.
- `connect_screen_test.dart`'s `_aPhone`, `_openTheKeyboard` and
  `_positions` are the helpers `B063`'s position tests use.
- `tester.platformDispatcher.textScaleFactorTestValue` reaches the
  screens through `CoreHarness`'s plain `MaterialApp` with no harness
  change.
- The kit dialog is reached in a test from the account screen's
  `Recovery kit` row and from the devices screen's new-device path, as
  `account_screen_test.dart` and `devices_screen_test.dart` do.

## Shared with tasks in flight

```yaml
B059 (being prepared): hides the copied kit from keyboards and
  clipboard history.
  shared:  mobile/lib/auth/recovery_kit_dialog.dart - B058 changes
           build (scrollable: true); B059 changes _saveIt's clipboard
           call. Different hunks
           mobile/doc/architecture/auth.md - different sections
  order:   B058 first. It is smaller and decided; B059 needs a platform
           call and a handset with SwiftKey. Whichever lands second
           re-runs the kit dialog's tests and keeps scrollable: true
T063 (being prepared): one shared yes/no dialog, sentences, fakes.
  shared:  devices_screen.dart, connect_screen.dart - confirmStep's
           import and call sites (T063) against _NameADevice and the
           recovery field (B058): different hunks
           passphrase_screen.dart (_remove) and offer_recovery_kit.dart
           (_AskFirst): if T063 folds these questions into its shared
           dialog, the same lines
  order:   B058 first; T063 then replaces those dialogs with its shared
           one, which must stay scrollable as confirmStep is today
F134 (review, editor), T079 (executing, editor test fakes): nothing
  shared
on the board, not in flight:
  B064: the rename hint, the passphrase fields' Enter, the connect
        screen's caution and focus after Cancel - same files, other
        lines
  B061: the passphrase and devices screens' buttons and the navigation
        bar - same files
  B184: the opening screen - nothing shared
```

## Risks

- **A drag that starts on the kit text selects instead of scrolling.**
  The kit is a `SelectableText` inside the new scroll view. Shown by a
  drag that starts on the kit and ends with the kit moved; if it
  selects, the kit is reached only by dragging the words above it,
  which the frames and the device show.
- **The rename dialog's buttons alone are taller than what the
  keyboard leaves.** `scrollable` scrolls the title and the field, not
  the buttons. On the test phone the estimate leaves room; a smaller
  phone or a taller keyboard would overflow again. The rename test
  shows it on the measured keyboard; past that it is a finding, not a
  fix here.
- **"I have saved this" is tappable before the kit is seen.** Sideways
  at 2.0 the kit is below the fold and the buttons are fixed. It was
  already possible upright for a person who does not read; V2 is where
  to veto.
- **A shorter label changes the field's spoken name** and the reveal
  button's ("Show Recovery code"). A test or script that finds the
  field by the old name breaks; the assumptions list where they are.
- **The device's non-linear scale differs from the test's linear
  2.0.** The test is harsher for large text; the device frames show
  the real scale.
- **Android 15's edge-to-edge sideways** puts the navigation bar at a
  side; a dialog's buttons near it are `B061`'s kind of fault, not
  this task's. The frames show whether one is hit.
