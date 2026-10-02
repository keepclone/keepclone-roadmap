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

`B063` (review) top-anchors the connect screen's column so that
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

# Goal

Every auth screen and dialog is usable at font scale 2.0, in both
orientations, with the keyboard up.

# Acceptance Criteria

- The kit dialog's content scrolls, and the kit text is reachable at
  2.0 landscape.
- The rename dialog does not overflow with the keyboard up.
- The join form's labels are read whole (wrapped, or moved where they
  fit).
- A widget test per screen at `textScaler: TextScaler.linear(2.0)` on a
  landscape phone size, asserting no overflow.
- On the connect screen in landscape with the keyboard up, focusing
  each field of the join form moves no control into a place a field
  occupied before the focus (a widget test comparing positions, and
  one device frame per field); `B063`'s anchored column is kept.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 8 (Galaxy S23, Android 16)
- `B063`'s `30-plan.md` (Risks, `showOnScreen`) and `50-result.md`
  (Follow-up 2: landscape not walked), 2026-09-27
