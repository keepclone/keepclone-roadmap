# Keep the account and sync screens clear of the navigation bar

# Abstract

On Android 15 and later the app is drawn under the phone's navigation
bar, and four screens let their content end there: the passphrase
screen's `Set passphrase` button sits half under the bar in portrait,
the Devices screen's bottom button runs under it on the right in
landscape, and the kept-copy review's last line stays under it at the
largest font. What is under the bar cannot be read, and a button there
takes a tap only on its visible strip.

# Context

Seen on a Galaxy S23, Android 16, three-button navigation:

```yaml
Account -> Passphrase, portrait:
  "Set passphrase" is half under the navigation bar; the page does
  not scroll it clear, and only its top strip takes a tap   (F111)
Account -> Devices, landscape:
  "Create a key for a new device" runs under the bar on the right edge
                                                            (F111)
the kept-copy review, font scale 2.0, fully scrolled:
  "…and the banner stops coming back." ends under the bar   (B145 step 10,
                                                             was B181)
```

**The cause, read at 3d04d23a.** Since Android 15 an app is drawn edge
to edge: the bars' area is part of the screen's body, and Flutter
reports it as the body's padding. Who honours that padding:

```yaml
ListView, padding null:     pads its scroll direction by it (the end
                            clears the bottom bar); the side padding is
                            handed to the children, which a ListTile
                            honours and a Padding or a button does not
ListView, padding given:    drops it entirely
SingleChildScrollView,
CustomScrollView:           never pad by it
SafeArea:                   pads by it, and tells its children it is used
```

The screens, by that table:

```yaml
has it (fixed here):
  passphrase  auth/passphrase_screen.dart:243   SingleChildScrollView,
                                                padding 24: bottom
  devices     auth/devices_screen.dart:209-236  ListView, padding null:
                                                bottom clear; sideways the
                                                button and the API keys
                                                heading are under a side bar
  copy review sync/copy_review_screen.dart:24, 481, 550
                                                both ListViews pass
                                                EdgeInsets.all(16): bottom
                                                and sides
  sync        sync/sync_screen.dart:92          CustomScrollView, ends in
                                                24 dp: bottom and sides
                                                (by reading; not seen)
checked, clear:
  account, settings, labels   ListView, padding null, rows are ListTiles
  connect, start              already inside a SafeArea
  opening                     a short centred column; its fit at the
                              largest font is B058's
not here:
  the notes list, the trash, the editor — the same gap by reading, in
  other slices, where Keep draws the content under the bar and keeps
  the last card clear of the new-note button: another fix
```

Decided (`30-plan.md`, Open to veto, rows 1 and 2): `B181`'s screen and
the Sync screen are taken in, so one task fixes every account and sync
screen with this cause; and content stops at the edge of the bar
rather than scrolling under it.

# Goal

On the account and sync screens, every line and every button can be
scrolled clear of the system bars and read and tapped whole, in
portrait and landscape, at any font size.

# Acceptance Criteria

- The passphrase screen, scrolled to its end in portrait, draws its
  buttons and the sentence under them wholly above the navigation bar.
- The Devices screen in landscape, with the bar on a side, draws
  `Create a key for a new device`, the API keys heading and every
  row's action wholly beside the bar; no row's margin is doubled.
- The kept-copy review at font scale 2.0, scrolled to its end, draws
  its last line wholly above the bar, in the compared, the lone and the
  copy-is-gone bodies; sideways, nothing of it is under a side bar.
- The Sync screen, scrolled to its end, draws its last row wholly above
  the bar; sideways, nothing of it is under a side bar.
- Each of the four is held by a widget test with a bottom inset and one
  with a side inset, red on the tree before the change.
- The account, settings, labels, connect, start and opening screens
  are named in the result as checked, with what showed them clear.
- The next screen's author is told why a scroll view can end under the
  bar: a trap on the shell's page, which `cairn context` hands out for
  every screen file.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.
- On a phone with three-button navigation: the passphrase screen in
  portrait, the Devices screen in landscape, and `B145`'s step 10, each
  read whole.

# Evidence

- `F111`'s device checks on the Galaxy S23 (Android 16), 2026-09-22
- `B145`'s device batch at dcb097b, step 10, and its frames
  `phone-B145-10-review-largest-font-scrolled.png` and
  `phone-B145-10-review-largest-font.png` in `B145`'s
  `artifacts-dcb097b/` (filed as `B181`)
- The lines above at 3d04d23a; Flutter's `BoxScrollView.buildSlivers`
  and `ListTile`'s side `SafeArea` in the pinned SDK
