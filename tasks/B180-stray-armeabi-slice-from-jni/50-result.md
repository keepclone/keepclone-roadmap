# Result — B180

## Commit

Two commits on `fix/B180-stray-armeabi-slice-from-jni`, from eb105d44:

```text
fix(mobile): let the app's abi filter be the only one the apk obeys

Flutter's Gradle plugin adds armeabi-v7a, arm64-v8a and x86_64 to
every build type's abiFilters, and the Android plugin unions that with
defaultConfig's. jni, pulled in by path_provider_android, builds every
ABI itself, so the APK carried lib/armeabi-v7a/libdartjni.so alone: a
32-bit phone installed it and would crash at start instead of refusing
the install. disable-abi-filtering switches the plugin's filters off.
```

```text
doc(mobile): say why the apk carries only the app's abis

The trap said --target-platform, not abiFilters, decides what the APK
carries, and the release row repeated it: the right symptom for the
wrong reason. The filter would have governed the engine too, had it
been the only one. The trap now states the union, names the jni route
and the property, and its tell catches a one-library ABI directory;
the release row lists the APK's lib/ to show it.

Closes B180
```

## Summary

`disable-abi-filtering=true` in `mobile/android/gradle.properties`
stops Flutter's Gradle plugin from adding its three default ABIs to
every build type, so `defaultConfig`'s `{arm64-v8a, x86_64}` is the
only `abiFilters` and governs every native library — the engine's, the
core's and `jni`'s. The APK no longer carries a lone
`lib/armeabi-v7a/libdartjni.so`. The trap, the Gradle comment and the
toolbox release row now tell that one mechanism. Where to look: the
trap's prose (`android-build.md`), which now carries the diagnosis.

## Changes

```yaml
mobile/android/gradle.properties:
  disable-abi-filtering=true, with a comment: what it switches off,
  the jni route, that any value (false included) has the effect
mobile/android/app/build.gradle.kts:
  the comment over ndk { abiFilters } only; the filter line unchanged
mobile/doc/architecture/android-build.md:
  pinned list gains `abi filter:`; the trap's heading becomes
  "Flutter's Gradle plugin widens `abiFilters`, and Gradle takes the
  union", binds += gradle.properties, prose states the union, the jni
  route, the property and what --target-platform still buys; the tell
  catches any extra lib/<abi>/ or one missing engine, app or core
doc/toolbox.md:
  the release row's --target-platform paragraph rewritten to the same
  mechanism; its code block gains `unzip -Z1 … 'lib/*'`
```

## Tests

```yaml
release (toolbox row, cargo ndk row first), unzip -Z1 'lib/*':
  arm64-v8a: libapp, libdartjni, libflutter, libkeepclone_flutter
  x86_64:    libapp, libdartjni, libflutter, libkeepclone_flutter
  grep -c '^lib/armeabi-v7a/': 0
debug (--debug --target-platform android-arm64,android-x64; the guard
  let it run), unzip -Z1 'lib/*':
  arm64-v8a: libVkLayer_khronos_validation, libdartjni, libflutter,
             libkeepclone_flutter
  x86_64:    libdartjni, libflutter, libkeepclone_flutter
  grep -c '^lib/armeabi-v7a/': 0
step 5, release without --target-platform: arm64-v8a and x86_64 only,
  each with all four libraries; no armeabi-v7a/ (40-log.md)
grep -c '^disable-abi-filtering=true$' gradle.properties: 1
grep 'two libraries in it instead of three' android-build.md: nothing
fvm flutter analyze: No issues found!
cairn arch check: the same 10 core/ notices as the baseline, no error
cairn context mobile/android/gradle.properties: names the new trap
golden path (emulator-5554, x86_64, --skip-build on the debug APK
  above): ALL CHECKS PASSED on the third run; the first two failed on
  host load (a mistyped address, an ANR), recorded in 40-log.md
```

## Documentation

The trap, the Gradle comment and the toolbox release row, read side by
side: one mechanism, told three times. Left alone deliberately:
"Running it" and every build line keep `--target-platform` (veto 3);
no debug row in `doc/toolbox.md` (D021's).

## Follow-up

- T029 cites the trap's old heading ("`--target-platform`, not
  `abiFilters`, decides what the APK carries"); the anchor is now
  `#flutters-gradle-plugin-widens-abifilters-and-gradle-takes-the-union`.
- D038 (what a Flutter upgrade has to re-check) should name
  `disable-abi-filtering`: a renamed property brings the union back
  with no build error.
- `golden_path_check.py` printed `[ok] typed http://10.0.2.2:8080`
  while the field held `http://100..02:8080` (under host load), then
  blamed the server; the typing step does not read the field back.
