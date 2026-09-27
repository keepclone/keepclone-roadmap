# Log — B180

Branch `fix/B180-stray-armeabi-slice-from-jni`, cut from eb105d44.

## Baseline, before any edit

```yaml
keepclone-dcb097b-debug.apk, unzip -Z1 'lib/*':
  arm64-v8a:   libVkLayer_khronos_validation, libdartjni, libflutter,
               libkeepclone_flutter
  armeabi-v7a: libdartjni            # the slice this task removes
  x86_64:      libdartjni, libflutter, libkeepclone_flutter
grep -c '^disable-abi-filtering=true$' gradle.properties: 0
grep 'two libraries in it instead of three' android-build.md: line 143
cairn arch check: 10 notices (unused may_depend_on, core/ only), no
  error — unrelated to this task
```

The property's name confirmed in the pinned SDK:
`FlutterPluginUtils.kt:39` `PROP_DISABLE_ABI_FILTERING =
"disable-abi-filtering"`, read at `FlutterPlugin.kt:169`.

## Checklist step 5: release without `--target-platform`

`fvm flutter build apk --release`, the property in place, the core
cross-built for arm64-v8a and x86_64:

```text
lib/arm64-v8a/libapp.so
lib/arm64-v8a/libdartjni.so
lib/arm64-v8a/libflutter.so
lib/arm64-v8a/libkeepclone_flutter.so
lib/x86_64/libapp.so
lib/x86_64/libdartjni.so
lib/x86_64/libflutter.so
lib/x86_64/libkeepclone_flutter.so
```

No `armeabi-v7a/`: the engine's arm32 libraries are now filtered like
jni's, so the diagnosis holds and the trap is written on it. The same
build still compiled `build/app/intermediates/flutter/release/
armeabi-v7a/app.so` and dropped it at packaging — which is what
`--target-platform` still saves, and why it stays on every line.

## The debug build ran under the guard

Veto 6's first spelling (`fvm flutter build apk --debug
--target-platform android-arm64,android-x64`) was not refused, so the
golden path ran `--skip-build` on that APK; the fallback was not
needed.

## Golden path: two failures from load, then a pass

On emulator-5554 (x86_64), host load average 9-12 from this task's own
Gradle builds just before:

- run 1: the connect screen got `http://100..02:8080` — `adb input
  text` dropped and reordered characters; "never answered" followed
- run 2: the address typed right, then an ANR dialog over the connect
  screen before the test returned

Neither is in the APK's native libraries: the app launched, drew and
took input both times. After the host load fell below 3, run 3 passed
every step (`ALL CHECKS PASSED`). Restoring the emulator afterwards hit
a System UI ANR as well, with the host load at 21 from outside this
session.

## Emulator left as found

`keepclone-dcb097b-debug.apk` reinstalled over the B180 build, data
cleared, joined to the golden-path account by API key and recovery
code (no passphrase) at `http://10.0.2.2:8080`; the list shows its
notes and "Everything is synced". `adb reverse tcp:8080 tcp:8080` is
in place.

## Branch tip

`fix/B180-stray-armeabi-slice-from-jni` at 85bd191a (two commits on
eb105d44: 5c130a20 the property, 85bd191a the docs, `Closes B180`).
