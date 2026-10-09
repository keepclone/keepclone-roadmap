# Fit the recovery kit, rename and join screens to the largest font sideways

# Abstract

With the system font at its largest and the phone turned sideways, the
recovery kit dialog runs off the screen and hides the kit, the device
rename dialog runs off with the keyboard up, and the join form's labels
are cut off ("Recovery code or passphra…"). Each should scroll, so that
every word of the kit can be reached. In landscape it is also unchecked
whether the connect screen, scrolling a focused field into view, moves a
button to where a finger is about to tap: the kind of move that once
made an unwanted second account.

# Context

A person with the system font at its largest turns the phone sideways:

```yaml
Account -> Recovery kit:
  the dialog overflows by 372 px; the kit text - the one thing the
  dialog is for - is off screen and cannot be scrolled to
Devices -> rename, keyboard up:
  the dialog overflows by 78 px
connect screen, join form:
  the field labels truncate - "Recovery code or passphra…"
where: mobile/lib/auth/recovery_kit_dialog.dart,
       mobile/lib/auth/devices_screen.dart (the rename dialog),
       mobile/lib/auth/connect_screen.dart
```

Each should scroll, and every word of the kit should be reachable.

## Widened, 2026-09-27: the connect screen's anchored column in landscape

`B063` (done) top-anchors the connect screen's column so that
nothing moves under a finger when the keyboard opens or the join form
appears — the move that put `Create a new account instead` where the
recovery field had just been drawn and made a second, orphan account.
Its plan left one move standing (Risks: "`showOnScreen` scroll on a
short phone or in landscape"): a focused field near the bottom is
scrolled into view by Flutter, which is a move. `B063`'s device steps
were walked in portrait only, and its widget tests are portrait
(`50-result.md`, Follow-up 2).

Landscape is where the viewport is shortest and where this task already
works on the same screen, so the check belongs here: in landscape, with
the keyboard up (and at font scale 2.0, this task's case), a field
scrolled into view must not bring a control — `Create a new account
instead` above all — into the place a field was drawn a moment before.
If it does, that is a bug of `B063`'s kind, fixed here with the
anchored column kept.

## Decided in preparation, 2026-10-09 (open to veto, `30-plan.md`)

```yaml
why the three break:
  dialogs:  an AlertDialog that is not `scrollable` gives its words a
            Flexible slot; a Column there overflows (the kit, the rename
            field) and a Text there is cut off without an error. Flutter
            also turns off Android's full-screen landscape keyboard
            (IME_FLAG_NO_FULLSCREEN), so a dialog must fit beside it
  labels:   Flutter draws a field's label on one line, with an ellipsis,
            and reserves one line's height for it; a label that wraps
            would overlap the field
the shape:
  dialogs:  every auth dialog scrolls its title and words and keeps its
            buttons fixed below, as Android's own dialogs do and as
            `confirmStep` already does
  labels:   a label names the field in a few words; anything longer goes
            into helper text, which wraps. "Recovery code or passphrase"
            becomes "Recovery code", helper "Your passphrase works here
            too. Leave empty when creating a new account."; the
            passphrase screen's "Current passphrase or recovery code"
            becomes "Current passphrase" (its helper already says the
            recovery code works)
  hints:    examples (`kc_…`, `XXXX-…`, an address) stay one line and
            may be cut: a cut example still shows its shape, and a
            hint that wraps makes its field a line taller for good
widened:    the passphrase screen's label and the other auth dialogs
            (the kit that could not be opened, the kit offer's two, the
            passphrase removal) are fixed here: the Goal is every auth
            screen, and each is the same one-line fault
```

# Goal

Every auth screen and dialog is usable at font scale 2.0, in both
orientations, with the keyboard up.

# Acceptance Criteria

At font scale 2.0, on a phone held sideways:

- The kit dialog's title and words scroll and its buttons stay on
  screen; every line of the kit can be scrolled to, for both purposes
  (the reminder and a new device's key).
- The rename dialog, with the keyboard up, does not overflow: its field
  is on screen above the keyboard, and Save and Cancel are reached by
  scrolling or the keyboard's action (the lead's decision of
  2026-10-09, plan V1's exception for this one dialog).
- Every other auth dialog (the kit that could not be opened, the kit
  offer's question and its "could not be made", the passphrase
  removal) can be scrolled to its last word, with its buttons on
  screen.
- Every label of the join form and of the passphrase screen is read
  whole, and so is every helper line under them, held upright as well
  as sideways.
- A widget test per screen and dialog above, at
  `TextScaler.linear(2.0)` on a landscape phone size, shows no overflow
  and the words reachable.
- On the connect screen with the keyboard up, focusing each field of
  the join form moves no control that acts (a button that sends, saves
  or creates) into a place a field occupied before the focus (a widget test comparing positions, and one device frame
  per field). `B063`'s anchored column is kept: its position tests
  pass with what they assert unchanged.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 8 (Galaxy S23, Android 16)
- `B063`'s `30-plan.md` (Risks, `showOnScreen`) and `50-result.md`
  (Follow-up 2: landscape not walked), 2026-09-27
- Flutter at the pin (`mobile/.fvmrc`): `AlertDialog.scrollable` and the
  Flexible slot (`material/dialog.dart`), the label's one-line `Text`
  (`material/input_decorator.dart`), `IME_FLAG_NO_FULLSCREEN`
  (Android `TextInputPlugin.java`); read 2026-10-09
