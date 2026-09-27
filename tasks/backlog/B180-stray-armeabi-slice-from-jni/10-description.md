# Keep the jni plugin's library from giving the APK an armeabi-v7a slice with no engine and no core

# Abstract

Built with `--target-platform android-arm64,android-x64`, the APK still
carries `lib/armeabi-v7a/libdartjni.so` and nothing else under that
ABI: no `libflutter.so`, no `libapp.so`, no `libkeepclone_flutter.so`.
The library comes from `jni`, a transitive plugin dependency. It is the
shape `mobile/doc/architecture/android-build.md`'s `--target-platform`
trap exists to prevent, arriving by a way the trap does not name: the
flag and `abiFilters` together did not keep it out.

# Context

Found on the device batch at dcb097b (its Findings 4), in the debug
APK. Checked here in the release APK the main checkout last built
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

So the release APK has it too.

### What such an APK does on a 32-bit device

`android-build.md` ("`--target-platform`, not `abiFilters`, decides what
the APK carries") says an APK with an `armeabi-v7a` slice lacking the
core "installs on a 32-bit device and dies at the first call into the
core". This slice lacks the engine as well, so it would die earlier, at
start. Without the slice, a 32-bit-only device refuses the install
(no matching ABI), which is the honest answer, since `armeabi-v7a` is
"neither pinned nor shipped" (the page's pinned list).

### Why v2.1

The page does not say such an APK fails to install; it says it installs
and then fails. Either way a 32-bit-only phone cannot run keepclone;
the stray slice turns a refusal at install into a crash at launch. A
64-bit phone picks `arm64-v8a` and is unaffected. Not a hazard on an
ordinary phone, so it can follow version 1, though it should land
before any APK is handed to someone whose phone is not known.

### Also

- `mobile/android/app/build.gradle.kts:95-103`'s `ndk { abiFilters }`
  comment says it governs what Gradle packs out of `jniLibs/`; a
  plugin's own native library under `armeabi-v7a` got past it. Why is
  not known: the plugin may build or pack it by a route the app
  module's filter does not see.
- The trap's tell ("an ABI directory with two libraries in it instead
  of three") does not catch a directory with one.

## Open questions

- The fix: a packaging exclude for `lib/armeabi-v7a/**` in the app's
  Gradle file, a filter that reaches the plugin, or a check on the
  built APK (in the build rows of `doc/toolbox.md`) that fails on any
  ABI directory without all three libraries.
- Whether the release APK should also stop carrying
  `libVkLayer_khronos_validation.so` (debug only here, so probably
  already right).

# Goal

An APK built by `doc/toolbox.md`'s rows carries exactly the ABIs the
core is built for, each with the engine, the app and the core, and no
other ABI directory.

# Acceptance Criteria

- `unzip -l` of a release APK built by the toolbox row lists no
  `lib/armeabi-v7a/` entry, and the same for the debug build.
- `android-build.md`'s `--target-platform` trap names this route (a
  plugin's library), and its tell catches a one-library ABI directory.
- `cd mobile && fvm flutter analyze` is clean, and the golden path
  still passes on a 64-bit device.

# Evidence

- The device batch at dcb097b, `phone-checks-dcb097b.md` (its build
  section and Findings 4); the APK `keepclone-dcb097b-debug.apk` in the
  batch's screenshots directory
- The main checkout's `app-release.apk` of 2026-09-22, listed above
- `mobile/doc/architecture/android-build.md`: the pinned list (`abis`)
  and the `--target-platform` trap (at dcb097b)
- `mobile/android/app/build.gradle.kts:95-103`; `mobile/pubspec.lock`
  (`jni` 1.0.3, transitive)
