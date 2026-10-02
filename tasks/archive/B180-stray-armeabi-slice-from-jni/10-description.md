# Keep the jni plugin's library from giving the APK an armeabi-v7a slice with no engine and no core

# Abstract

Built with `--target-platform android-arm64,android-x64`, the APK still
carries `lib/armeabi-v7a/libdartjni.so` and nothing else under that
ABI: no `libflutter.so`, no `libapp.so`, no `libkeepclone_flutter.so`.
The library comes from `jni`, a plugin `path_provider_android` pulls in.
It gets past the app's `ndk { abiFilters }` because Flutter's Gradle
plugin adds `armeabi-v7a`, `arm64-v8a` and `x86_64` to every build
type's `abiFilters`, and the Android Gradle plugin takes the **union**
of the build type's filters and `defaultConfig`'s. The app's filter
has never been the only filter; `--target-platform` hid that for the
engine, and a plugin that builds its own native code shows it.

# Context

Found on the device batch at dcb097b (2026-09-27), in the debug APK.
Checked here in the release APK the main checkout last built
(2026-09-22, `mobile/build/app/outputs/flutter-apk/app-release.apk`;
its commit and flags are not recorded, but `libapp.so` only under
arm64-v8a and x86_64 says `--target-platform` was used):

```yaml
debug_dcb097b:
  arm64-v8a:   libflutter, libkeepclone_flutter, libdartjni,
               libVkLayer_khronos_validation
  x86_64:      libflutter, libkeepclone_flutter, libdartjni
  armeabi-v7a: libdartjni only
release_2026-09-22:
  arm64-v8a:   libapp, libflutter, libkeepclone_flutter, libdartjni
  x86_64:      libapp, libflutter, libkeepclone_flutter, libdartjni
  armeabi-v7a: libdartjni only
```

### Where the library comes from, and why the filter lets it through

```yaml
dependency: path_provider (direct) -> path_provider_android 2.3.1
            -> jni 1.0.3 (transitive; also jni_flutter)
jni/android/build.gradle: a library module with externalNativeBuild
            (CMake, ../src/CMakeLists.txt) and no abiFilters of its
            own, so it builds every ABI the NDK offers
flutter_tools/gradle/src/main/kotlin/FlutterPlugin.kt:168-178
            (Flutter 3.41.9): unless the project has the property
            `disable-abi-filtering`, and unless splits-per-abi is on,
            every build type existing at apply time gets
            abiFilters.clear() then DEFAULT_PLATFORMS = armeabi-v7a,
            arm64-v8a, x86_64. `profile` is created after it with
            initWith(debug), so it inherits the same three.
AGP 8.11.1 MergedNdkConfig.append: abiFilters.addAll — defaultConfig,
            flavours and build type are unioned, never narrowed
effective filter: {arm64-v8a, x86_64} U {armeabi-v7a, arm64-v8a,
            x86_64} = three ABIs. The 32-bit x86 build jni makes is
            filtered out; armeabi-v7a is not
```

So `android-build.md`'s trap ("`--target-platform`, not `abiFilters`,
decides what the APK carries") names the right symptom for the wrong
reason: `abiFilters` would govern the engine's libraries too, if the
app's filter were the only one. `build.gradle.kts:95-103`'s comment and
`doc/toolbox.md`'s release row repeat the same reason.

### What such an APK does on a 32-bit device

`android-build.md` says an APK with an `armeabi-v7a` slice lacking the
core "installs on a 32-bit device and dies at the first call into the
core". This slice lacks the engine as well, so it would die earlier, at
start. Without the slice, a 32-bit-only device refuses the install
(`INSTALL_FAILED_NO_MATCHING_ABIS`), which is the honest answer, since
`armeabi-v7a` is "neither pinned nor shipped" (the page's pinned list).

### Why v2.1

Either way a 32-bit-only phone cannot run keepclone; the stray slice
turns a refusal at install into a crash at launch. A 64-bit phone picks
`arm64-v8a` and is unaffected. Not a hazard on an ordinary phone, so it
can follow version 1, though it should land before any APK is handed to
someone whose phone is not known.

### Settled in preparation

- The fix takes the Flutter plugin's filters out, so the app's
  `defaultConfig` filter is the only one (`30-plan.md`, open to veto,
  with the alternatives).
- `libVkLayer_khronos_validation.so` is in the debug APK only; the
  release listing above has none. Nothing to do here.
- `--target-platform` stays on every build line: it is still what keeps
  Flutter from compiling `libapp.so` for an ABI that is then dropped.

# Goal

An APK built by `doc/toolbox.md`'s rows carries exactly the ABIs the
core is built for, each with the engine, the app and the core, and no
other ABI directory — because the app's own `abiFilters` is the only
filter Gradle applies, not because of which plugins happen to build
native code.

# Acceptance Criteria

- `unzip -l` of a release APK built by the toolbox row lists no
  `lib/armeabi-v7a/` entry, and the same for the debug build.
- The ABI directories in the release APK are exactly `arm64-v8a` and
  `x86_64`; in the debug APK, only ABIs from that pair.
- `android-build.md`'s trap states the mechanism (Flutter's plugin
  widens every build type's `abiFilters`, AGP unions them with
  `defaultConfig`'s, and what this app does about it), names the plugin
  route, and its tell catches an ABI directory with any library
  missing — including one with a single library.
- `build.gradle.kts`'s `abiFilters` comment and `doc/toolbox.md`'s
  release row say the same thing as the trap.
- `cd mobile && fvm flutter analyze` is clean, and the golden path
  still passes on a 64-bit device.

# Evidence

- The device batch at dcb097b (a debug build of main, 2026-09-27, built
  with `--target-platform android-arm64,android-x64`): the APK held
  `libkeepclone_flutter.so` and `libflutter.so` for arm64-v8a and
  x86_64, and `lib/armeabi-v7a/libdartjni.so` alone; the APK is
  `{keepclone}/screenshots/keepclone-dcb097b-debug.apk`
- The main checkout's `app-release.apk` of 2026-09-22, listed above
- `mobile/doc/architecture/android-build.md`: the pinned list (`abis`)
  and the `--target-platform` trap (at dcb097b)
- `mobile/android/app/build.gradle.kts:95-103`; `mobile/pubspec.lock`
  (`jni` 1.0.3, transitive)
- Flutter 3.41.9 `packages/flutter_tools/gradle/src/main/kotlin/`
  `FlutterPlugin.kt:138-178` and `FlutterPluginUtils.kt:39,209`
  (`disable-abi-filtering`, read with `hasProperty`)
- AGP 8.11.1 `com.android.build.gradle.internal.core.MergedNdkConfig`
  (`append` calls `Set.addAll` on `abiFilters`; read with `javap`)
- `jni-1.0.3/android/build.gradle` in the pub cache
