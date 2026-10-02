# Result

## Commit

```text
fix(notes): close the drawer on back in notes instead of the app

On Notes with nothing selected the screen's PopScope could pop, so the
app told Android it does not handle back. Opening the drawer sends no
new navigation notification, so Android kept that answer and back
closed the app with the drawer open. The widget tests missed it: they
drove handlePopRoute over a host route. canPop now also needs the
drawer shut, and new tests read what the app tells Android with the
list as the first route.

Closes B104
```

## Summary

`canPop` on the list's `PopScope` is now `!selecting && showing Notes
&& drawer shut`. The drawer's state comes from `onDrawerChanged` into a
`ValueNotifier<bool>`; a `ValueListenableBuilder` around the scope
rebuilds only the scope (the screen is its child). Changing `canPop`
makes the route send a fresh `NavigationNotification`, so the app tells
Android it handles back while the drawer is open and hands back again
once it closes. `_stepBack` is unchanged and closes the drawer first.

## Changes

- `mobile/lib/notes/list/notes_list_screen.dart` — `_drawerOpen`
  notifier (field, dispose), set in `onDrawerChanged` beside the label
  read; `canPop` includes it; `_stepBack`'s doc names both traps.
- `mobile/test/notes/list/notes_list_back_test.dart` — a second group,
  "what Android is told, with the list as the first route", recording
  `SystemNavigator.setFrameworkHandlesBack` and `SystemNavigator.pop`
  over `SystemChannels.platform` with the screen as `MaterialApp.home`
  and the lifecycle resumed: Notes drawer by button and by edge drag;
  Archive, Trash and Work with the drawer open and after back; a
  selection on Notes; Notes shut and empty (back pops the app); the
  list disposed with its drawer open. The existing group and `_Host`
  are untouched.
- `mobile/doc/architecture/notes-list.md` — the rule's sentence names
  the drawer; the old trap's ending no longer says the framework closes
  the drawer on Notes; new trap "A drawer on the first route leaves
  back with Android while the PopScope can pop", bound to the screen
  and the back test.

## Tests

- New Notes tests red on 6a34cb1's code (`Expected: true, Actual:
  <false>`), green after; mutation `canPop: leaves` red again.
- `fvm dart format .` no change; `fvm flutter analyze` clean;
  `fvm flutter test` all green (lines in 40-log.md).
- Not run on a device in this execution (no emulator or adb); walked
  on 2026-09-24, see Device check.

### Device steps for the maintainer's next APK check

1. `B095` step 4: Archive, open the drawer, back — the drawer closes,
   Archive stays. Back again — Notes.
2. `B095` step 5: Notes, open the drawer by the menu button, back — the
   drawer closes, Notes stays, the app stays open. Back again — the app
   closes. Repeat with the drawer opened by an edge swipe.
3. `B095` step 7 as written there.
4. Predictive back on Notes: with the drawer shut and nothing selected,
   a slow back swipe previews "back to home"; with the drawer open, it
   does not (the drawer closes instead).

## Documentation

`mobile/doc/architecture/notes-list.md` as above. Nothing else.

## Follow-up

None found.

## Device check

```yaml
date:    2026-09-24
by:      the lead's agent (emulator); the maintainer (phone)
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
devices: emulator-5554; the Galaxy S23
frames:  {keepclone}/screenshots/checks-e6a87a6 (emulator only)
```

- **Step 1, Archive, the drawer, back: PASS (emulator).** The drawer
  closed and Archive stayed; back again went to Notes.
  Frames: `B104-archive-drawer-back.png`, `B104-archive-back-notes.png`.
- **Step 2, Notes, the drawer by the menu button: PASS (emulator).**
  Back closed the drawer and the app stayed; back again left the app
  (the launcher took the top afterwards).
  Frames: `B104-notes-drawer-open.png`, `B104-notes-drawer-back.png`.
- **Step 2, the drawer by an edge swipe: NOT SHOWN on the emulator,
  PASS on the phone.** On the emulator the injected swipe neither
  opened the drawer nor went back. On the phone, back closed the
  drawer and the app stayed open; back again closed the app.
- **Step 3, `B095` step 7:** not walked here; it was accepted on
  044e912 (`B095`'s Device check).
- **Step 4, predictive back: PASS (phone).** With the drawer shut, a
  slow back swipe showed the "back to home" preview; with the drawer
  open, it showed none and closed the drawer.
