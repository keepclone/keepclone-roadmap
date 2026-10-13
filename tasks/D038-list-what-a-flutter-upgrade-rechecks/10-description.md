# List what a Flutter upgrade has to re-check

# Abstract

Which processor types the APK carries rests on a setting Flutter's build
plugin reads by name (`disable-abi-filtering`); an upgrade that renames
or drops it builds without an error and ships the stray 32-bit library
again, and a phone that installs it crashes at start. Nothing says what
a bump of the Flutter version in `mobile/.fvmrc` has to re-check: this
setting, the lowest Android version Flutter supports (24 today), and the
Dart version `flutter_rust_bridge` needs are each written down only on
the page where each causes trouble.

# Context

Found in `B180`'s preparation, 2026-09-27 (its plan, Risks: "A Flutter
upgrade could rename or drop the property, and the union comes back
without a build error"). No task covers Flutter upgrades, and no page
lists what one re-checks.

```yaml
facts tied to Flutter's version, at d7080225, read in the pinned SDK:
  disable-abi-filtering (B180, mobile/android/gradle.properties):
    the Flutter Gradle plugin skips its every-build-type abiFilters
    (armeabi-v7a, arm64-v8a, x86_64) when the project has the
    property; the name is a constant in the plugin's
    FlutterPluginUtils.kt. Renamed or dropped, AGP unions them with
    the app's filter again and jni's libdartjni.so ships alone in
    lib/armeabi-v7a/ - a phone installs it and crashes at start.
    The tell is the release row's listing, at the next build only
  minSdk (android-build.md, the minSdk trap):
    flutter.minSdkVersion (the plugin's FlutterExtension.kt) is the
    app's floor, and a build migration rewrites a literal 16-23; a
    new Flutter may move the floor, and doc/prototype.md's Android
    line and a heading anchor carry the number
  flutter_rust_bridge (doc/toolbox.md, the generator's install row;
    core/doc/architecture/bindings.md, the three-sides trap):
    the pub package's Dart constraint ties it to the Flutter pin; "a
    bump here follows a bump of mobile/.fvmrc, never precedes it"
  others found while preparing (each silent, or seen only in output):
    flutter.ndkVersion, which ANDROID_NDK_HOME and cargo ndk follow;
    the release build type's R8, which the plugin turns on and the
    app turns off after it; Flutter's warnings about the Gradle, AGP
    and Kotlin versions in mobile/android/; its migrations, which
    rewrite Gradle files on disk; the Dart formatter the generator
    calls; and the framework facts pages cite by line in the pinned
    SDK (auth.md, editor.md, notes-list.md, bindings.md)
where the pin is: mobile/doc/architecture/android-build.md, "What is
  pinned, and where"; ADR-0010 is the rule that the toolchain travels
  with the repository
```

Each fact is written where it bites, which is right for the person who
hits it and useless for the person about to cause it: a bump of
`.fvmrc` is one line, and nothing points from it to those places.

Decided (defaults under a lead, open to veto in `30-plan.md`):

- **Where the list lives:** a heading of its own in android-build.md,
  right under the pin table, with a `trap:` block bound to
  `mobile/.fvmrc`, so `cairn context mobile/.fvmrc` names it. The pin
  table's `flutter:` line points at it.
- **The bump's one command gets a toolbox row:** `cd mobile && fvm
  install`, which fetches the version `.fvmrc` names. The toolbox's own
  rule is that a toolchain command without a row is not shipped.
- **No new gate.** The grep of the plugin's source for the property's
  name is a line in the list, run by hand at a bump; a build-time
  check would be code, and its own task.
- `B180`'s trap already names the upgrade risk in its own prose; the
  list links to it and does not repeat the mechanism.

# Goal

Someone bumping Flutter's pin finds, from the pin, every fact that the
bump can silently break, and the check that shows each one still holds.

# Acceptance Criteria

- The place that names Flutter's pin also names what a bump re-checks:
  at least `disable-abi-filtering` still being read by the plugin (and
  the `unzip` listing that shows it), `flutter.minSdkVersion`'s floor,
  and the Dart version against `flutter_rust_bridge`'s constraint and
  the two pubspecs — each by a link to the page that explains it, and
  each with the check that answers it.
- `cairn context mobile/.fvmrc` names the list.
- The list writes no Flutter, Dart or NDK version number; it names
  where each is pinned or read.
- Besides android-build.md, only its row in
  `mobile/doc/architecture.md` and a new `cd mobile && fvm install` row
  in `doc/toolbox.md` change.

# Evidence

- `B180`'s `30-plan.md`, Risks, 2026-09-27; its `50-result.md`,
  Follow-up
- `mobile/doc/architecture/android-build.md:26-47` (the pin table),
  `:108-129` (minSdk), `:131-179` (the abiFilters trap; `:167-168`
  name the upgrade risk), at d7080225
- `doc/toolbox.md:687-701` (the generator's pin follows `.fvmrc`),
  `:737-742` (the generator runs `fvm install` and strips `.fvmrc`'s
  newline), at d7080225
- the pinned SDK's `packages/flutter_tools/gradle/src/main/kotlin/`:
  `FlutterPluginUtils.kt` (`PROP_DISABLE_ABI_FILTERING`),
  `FlutterExtension.kt` (`minSdkVersion`, `ndkVersion`),
  `FlutterPlugin.kt` (`isMinifyEnabled = true`),
  `DependencyVersionChecker.kt` (the Gradle, AGP, Kotlin and minSdk
  warnings)
