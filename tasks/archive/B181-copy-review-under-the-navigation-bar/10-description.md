# Keep the kept-copy review's last line clear of the navigation bar

**Deprecated, 2026-10-09: replaced by `B061`.** The lead's decision in
preparing B061, not reviewed by the maintainer: the kept-copy review's
last line sits under the navigation bar for the same reason as the
passphrase and devices screens' buttons (the screen body drops the
system bars' padding), and the fix is the same one line per screen, so
B061 takes this screen and the sync screen with its own. The text below
stays as the record of what was seen.


# Abstract

At the largest font size, the screen that reviews a kept copy of a note,
scrolled to its end, leaves its last line ("…the banner stops coming
back.") under the phone's navigation bar. The Got it button can be
reached, but the sentence that says what it does cannot be read whole.

# Context

Found in `B145`'s device step 10 (the lead's phone batch,
2026-09-27): a Galaxy S23, three-button navigation, `font_scale` 2.0,
the lone-copy review ("The kept copy", one button *Got it*).

```yaml
seen: fully scrolled, "The copy stays as a note of its own, and the
  banner stops coming back." ends with "coming back." drawn under the
  navigation bar; the list cannot scroll further
where (mobile/lib/sync/copy_review_screen.dart, at ff4cfbc8):
  24       const _padding = EdgeInsets.all(16)
  402-403  the compared/lone body: ListView(padding: _padding, ...)
  464-465  the copy-is-gone body: ListView(padding: _padding, ...)
likely_cause: >-
  a ListView adds the MediaQuery padding (the system bars' insets) only
  when its own padding is null; an explicit EdgeInsets.all(16)
  replaces it, so the last child can end under the bar. Edge-to-edge
  is the default on Android 15+, which is why it shows on this phone.
  Presumed from the code, not confirmed in a widget test.
```

At a normal font scale the list is shorter than the screen and the gap
does not show; at 2.0 the list scrolls and its end meets the bar.

## Neighbours

- `B061`: the same mechanism on the passphrase and Devices screens
  (`auth/`), its goal scoped to the auth screens' buttons. This screen
  is in `sync/`, so it is filed on its own; if the maintainer wants one
  sweep of every scrolling body with an explicit padding, the two fold
  into `B061`.
- `B058`: the auth dialogs at font scale 2.0 in landscape (overflow),
  a different defect.

# Goal

Every line of the kept-copy review screen, in both of its bodies, can
be scrolled clear of the system bars at font scale 2.0.

# Acceptance Criteria

- Fully scrolled, the review's last line ends above the navigation bar
  at font scale 2.0, in the compared, the lone and the copy-is-gone
  bodies.
- A widget test with a bottom `viewPadding` and
  `TextScaler.linear(2.0)` asserts the last line is laid out above the
  inset once scrolled to the end.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.
- Device check: `B145`'s step 10 again on a phone; the last line reads
  whole.

# Evidence

- The device batch at dcb097b (a debug build of main, Galaxy S23, 2026-09-27), B145 step 10: at `font_scale` 2.0 the
  review is readable and scrolls to *Got it*, but its last line
  ("…stops coming back.") ends under the navigation bar even fully
  scrolled. Frames in `B145`'s `artifacts-dcb097b/`:
  `phone-B145-10-review-largest-font-scrolled.png` (the last line under
  the bar) and `phone-B145-10-review-largest-font.png`
- `mobile/lib/sync/copy_review_screen.dart:24, 402-403, 464-465` at
  ff4cfbc8
