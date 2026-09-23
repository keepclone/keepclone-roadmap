# Paint the Android launch window in the stored theme mode

# Abstract

The launch window is drawn before Flutter and follows the phone's night
mode: a dark choice on a light phone flashes a light window (and back).

# Context

```yaml
mobile/android/app/src/main/res/:
  values/styles.xml        LaunchTheme, NormalTheme: Theme.Light
  values-night/styles.xml  the same on Theme.Black, picked by the phone
mobile/android/.../dev/keepclone/keepclone/MainActivity.kt  no theme
mobile/lib/settings/theme_mode_store.dart:23-35  `shell.theme_mode`, in
                           the keystore, read before runApp (main.dart:36-47)
mobile/doc/architecture/settings.md:108-113  the gap, fix not taken
```

`F121` took default #8: the window keeps following the phone. The fix
it named: API 31+ `UiModeManager.setApplicationNightMode`, persisted by
the system per app and applied before the window — written when the
choice is made (re-asserted at start) through a platform channel, in
`android/`. The old client showed the same window, so this is v4.

Open: below API 31, leave the gap, or take AppCompat's
`setDefaultNightMode` (a new dependency, and it applies only after the
activity starts)?

# Goal

On API 31+, the launch window is in the mode the person chose.

# Acceptance Criteria

- Choosing a mode sets the app's night mode natively; system clears it.
- A widget test over a fake channel: each choice sends its mode.
- By hand, API 31+: dark chosen, phone light, a cold start shows no
  light frame. `settings.md`'s trap says how the gap closed.
- `fvm flutter analyze`, `fvm flutter test` clean; the APK builds.

# Evidence

`F121`'s `30-plan.md` #8 and `50-result.md`; the lines above at `8b8dcf1`.
