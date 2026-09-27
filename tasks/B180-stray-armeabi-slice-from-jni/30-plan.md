# Plan — B180

Prepared 2026-09-27, with the maintainer away. No question was put to
the maintainer; the defaults taken are listed under **Open to veto**,
and none of them touches an ADR. Nothing is held for the maintainer.

## Analysis

```yaml
what the APK carries today (both build types, --target-platform
android-arm64,android-x64):
  arm64-v8a, x86_64: engine, app (release), core, libdartjni
  armeabi-v7a:       libdartjni.so alone

where libdartjni.so comes from:
  mobile/pubspec.yaml: path_provider ^2.1.6 (direct)
  -> path_provider_android 2.3.1 -> jni ^1.0.0, jni_flutter ^1.0.1
  mobile/pubspec.lock:331-338: jni 1.0.3, transitive
  jni-1.0.3/pubspec.yaml: android: ffiPlugin: true
  jni-1.0.3/android/build.gradle: com.android.library with
    externalNativeBuild { cmake { path "../src/CMakeLists.txt" } }
    and no abiFilters: the NDK's default ABIs are all built

why the app's filter does not stop it:
  mobile/android/app/build.gradle.kts:95-103:
    defaultConfig { ndk { abiFilters += arm64-v8a, x86_64 } }
  Flutter 3.41.9 flutter_tools/gradle/.../FlutterPlugin.kt:138-178,
  inside apply(), so before the app's android {} block is evaluated:
    if no splits-per-abi and !project.hasProperty("disable-abi-filtering"):
      every build type: ndk.abiFilters.clear()
                        + armeabi-v7a, arm64-v8a, x86_64
    FlutterPlugin.kt:249-255: `profile` = initWith(debug), after it
  AGP 8.11.1 MergedNdkConfig.append: abiFilters.addAll
    variant filter = defaultConfig U build type
                   = {armeabi-v7a, arm64-v8a, x86_64}
  jni's x86 (32-bit) build is dropped — not in the union;
  its armeabi-v7a build is packed — in the union

what the docs say about it (all three give the wrong reason):
  mobile/doc/architecture/android-build.md:124-141, the trap
    "`--target-platform`, not `abiFilters`, decides what the APK
    carries": says abiFilters governs only jniLibs/; its tell is
    "an ABI directory with two libraries in it instead of three"
  mobile/android/app/build.gradle.kts:95-100, the comment over ndk {}
  doc/toolbox.md:748-752, the release row's "--target-platform is not
    optional here" paragraph
```

```text
SD  how a native library reaches the APK today

 app/build.gradle.kts        FlutterPlugin.apply()       AGP variant
 defaultConfig.ndk           buildTypes.forEach          merge
   {arm64, x86_64} ─────┐      {v7a, arm64, x86_64} ──┐
                        └──────────────┬──────────────┘
                                       ▼
                          union: {v7a, arm64, x86_64}
                                       │ filters merged native libs
  jni (CMake: v7a, arm64, x86, x86_64) ┤  → v7a, arm64, x86_64 kept
  engine jars (--target-platform:      │  → arm64, x86_64 only,
    arm64, x86_64 only)                │    because only those jars
  jniLibs/ (cargo ndk: arm64, x86_64)  ┘    were ever added
```

With `disable-abi-filtering` present, FlutterPlugin skips its block and
the union is the app's `{arm64-v8a, x86_64}` alone.

## Implementation Strategy

Make the app's `defaultConfig` filter the only one Gradle applies, by
switching off the Flutter plugin's own filter with the property the
plugin reads for exactly that: `disable-abi-filtering=true` in
`mobile/android/gradle.properties`. One line, no evaluation-order
reasoning, and `abiFilters` then governs every native library in the
APK — plugins', the engine's and the core's alike.

Then make the three places that explain the filter say what is true:
the trap in `android-build.md` (heading, prose, binds, tell), the
comment over `ndk {}` in `build.gradle.kts`, and the release row in
`doc/toolbox.md`. `--target-platform` stays on every build line: it no
longer guards the APK's contents, but it still keeps Flutter from
compiling `libapp.so` for an ABI Gradle then drops.

Shapes rejected on the way (the first three are the veto alternatives):

- `buildTypes.configureEach { ndk { abiFilters.clear(); += … } }` in
  the app's Gradle file — works, and keeps everything in one file, but
  holds only because the plugin sets its filters in `apply()`, before
  the app's block; a Flutter that moved that into `finalizeDsl` would
  undo it silently.
- `packaging { jniLibs { excludes += "lib/armeabi-v7a/**" } }` — names
  the one ABI that leaks today instead of the two that ship; the next
  ABI Flutter adds to its defaults leaks the same way, and the filter's
  comment stays wrong.
- `splits { abi { … } }` — produces one APK per ABI; changes what is
  installed and handed out, for a problem that is one filter wide.
- A new toolbox row or script that checks the built APK — a gate for a
  mistake this change removes the cause of; the trap's tell and the
  release row's listing line carry the check by hand.

## Open to veto

| # | Default taken | Why | Alternative |
|---|---|---|---|
| 1 | `disable-abi-filtering=true` in `mobile/android/gradle.properties`, with a comment saying what it switches off and why | The plugin's own switch for an app that sets its own filters; one line; independent of when the plugin configures build types | (a) `buildTypes.configureEach` clear-and-set in `build.gradle.kts` — one file, but order-dependent; (b) `packaging.jniLibs.excludes` for `lib/armeabi-v7a/**` — a deny-list, symptom only |
| 2 | `defaultConfig { ndk { abiFilters } }` stays where it is, as the only filter; only its comment changes | It already names the two ABIs the core is built for; moving it adds nothing | Move the list to a named `val` shared with nothing — no second reader exists |
| 3 | `--target-platform` stays on every build line (toolbox rows, `golden_path_check.py`, "Running it") | Still saves compiling `libapp.so` for arm32; removing it is a separate question with no gain here | Drop it now that the filter holds — more change, no user-visible effect |
| 4 | The trap keeps its place in `android-build.md` but its heading becomes the new claim, e.g. "Flutter's Gradle plugin widens `abiFilters`, and Gradle takes the union"; binds gain `mobile/android/gradle.properties` | A heading states the claim; the old one is now false | Keep the old heading and add a paragraph — leaves a false claim as the title |
| 5 | No APK-checking script or new toolbox row; the release row's code block gains one `unzip -Z1 … 'lib/*'` line and the trap's tell becomes "any `lib/<abi>/` other than `arm64-v8a` and `x86_64`, or one missing the engine, app or core" | The cause is removed; a check by hand is proportionate to a v2.1 bug | A `tool/` script failing on a malformed ABI directory, as a toolbox row |
| 6 | The debug APK for the gate is built with the batch's spelling (`fvm flutter build apk --debug --target-platform android-arm64,android-x64`); if the guard refuses it (no row until D021), the APK `golden_path_check.py` builds is the debug APK checked | D021 owns a debug row; this task does not add it | Add the debug row here — D021's scope |

## Files to Modify

```yaml
mobile/android/gradle.properties:
  add disable-abi-filtering=true, with a comment: Flutter's plugin
  otherwise adds armeabi-v7a, arm64-v8a, x86_64 to every build type,
  Gradle unions that with defaultConfig's, and a plugin's own native
  build (jni) then ships an armeabi-v7a slice; the plugin reads the
  property with hasProperty, so any value — `false` included — switches
  its filter off
mobile/android/app/build.gradle.kts:
  the comment over ndk { abiFilters } (95-100) — it is now the only
  filter and governs every native library, pointing at the property
  and the trap; the filter line itself does not change
mobile/doc/architecture/android-build.md:
  the trap at 124-141 — heading, mechanism (plugin's filters, the
  union, the property), the jni route as the case that showed it,
  binds += mobile/android/gradle.properties, a tell that catches a
  one-library directory; the pinned list gains an `abi filter:` line
  if it reads better there than in the trap alone
doc/toolbox.md:
  the release row's "--target-platform is not optional here" paragraph
  (748-752) — what --target-platform still buys, what the filter now
  guarantees; one listing line in its code block
```

## Task Checklist

1. Baseline, before any edit: the listing of
   `{keepclone}/screenshots/keepclone-dcb097b-debug.apk`
   (or a fresh build at the start commit) shows `lib/armeabi-v7a/`;
   record it in `40-log.md`.
2. Add the property to `gradle.properties`.
3. Build the release APK by the toolbox rows (the `cargo ndk` row
   first, so `jniLibs/` holds the core); prove: its `lib/` holds
   exactly `arm64-v8a` and `x86_64`, each with `libapp.so`,
   `libflutter.so`, `libkeepclone_flutter.so` (and `libdartjni.so`).
4. Build the debug APK (veto #6); prove: no `lib/armeabi-v7a/`.
5. Prove the mechanism, not only the symptom: a release build
   **without** `--target-platform` (the release row's heading spelling)
   carries no `armeabi-v7a` directory either — the engine's arm32
   libraries are now filtered like jni's. Record the listing in
   `40-log.md`; the trap's new prose rests on it. If it does carry one,
   the diagnosis above is wrong: stop and report rather than write the
   trap.
6. Rewrite the trap, the Gradle comment and the toolbox paragraph to
   agree with each other and with steps 3-5.
7. Run the golden path on a 64-bit device or the x86_64 emulator; list
   the APK it built.
8. Run the done gate.

## Boundaries

- **No dependency change.** `pubspec.yaml`, `pubspec.lock`,
  `path_provider`'s version and any `dependency_overrides` stay as
  they are; the fix is in the app's build, not in which plugins ship.
- **One filter mechanism.** No `packaging { jniLibs { excludes } }`,
  no `splits`, no build-type `abiFilters` beside the property: two
  mechanisms that agree today disagree after the next edit.
- **The shipped ABIs do not change.** `arm64-v8a` and `x86_64`, in
  `abiFilters`, in the `cargo ndk` row and in the pinned list;
  `armeabi-v7a` stays neither pinned nor shipped.
- **`--target-platform` stays** on every line that carries it:
  `doc/toolbox.md`'s rows, `mobile/tool/golden_path_check.py`'s build
  (`build_and_install`), `android-build.md`'s "Running it".
- **Nothing else in `build.gradle.kts` moves**: the `rustls` maven
  repository and its `cargo metadata` call, `isMinifyEnabled` /
  `isShrinkResources` (T025's), signing (T029's), `minSdk`.
- **No debug-build row in `doc/toolbox.md`** — D021's.
- **No other task's files.** T029 cites the trap's old heading; that is
  a finding for the lead, not an edit here.
- No ADR changes; `frontend/` is not read for this or touched.

## Definition of done

Paths from the repository root unless the line starts with `cd`.

```sh
grep -c '^disable-abi-filtering=true$' mobile/android/gradle.properties
                                            # 1
cd mobile && fvm flutter analyze            # No issues found!
cairn arch check                            # clean; the trap's binds
                                            # resolve
cairn context mobile/android/gradle.properties
                                            # names the rewritten trap

# release, by the toolbox rows (cargo ndk row first)
cd mobile && fvm flutter build apk --release \
  --target-platform android-arm64,android-x64
unzip -Z1 mobile/build/app/outputs/flutter-apk/app-release.apk 'lib/*'
                  # arm64-v8a/ and x86_64/ only, each with libapp.so,
                  # libflutter.so, libkeepclone_flutter.so,
                  # libdartjni.so
unzip -Z1 mobile/build/app/outputs/flutter-apk/app-release.apk \
  | grep -c '^lib/armeabi-v7a/'             # 0

# debug (veto #6: this spelling, or the golden path's own build)
cd mobile && fvm flutter build apk --debug \
  --target-platform android-arm64,android-x64
unzip -Z1 mobile/build/app/outputs/flutter-apk/app-debug.apk \
  | grep -c '^lib/armeabi-v7a/'             # 0

# golden path, 64-bit device or the x86_64 emulator
cd mobile && python3 tool/golden_path_check.py --device <serial> \
  --server-url <url>                        # passes
unzip -Z1 mobile/build/app/outputs/flutter-apk/app-debug.apk \
  | grep -c '^lib/armeabi-v7a/'             # 0

grep -n 'two libraries in it instead of three' \
  mobile/doc/architecture/android-build.md  # nothing
```

By hand, recorded in `40-log.md`: checklist step 5's listing (a release
build without `--target-platform`, no `armeabi-v7a/`), and a read of
the trap, the Gradle comment and the toolbox paragraph side by side —
one mechanism, told the same way three times.

## Risks

- **The property is read with `hasProperty`.** Any value switches the
  plugin's filter off; `disable-abi-filtering=false` would too. The
  comment says so, so nobody "turns it back on" by flipping the value.
- **A Flutter upgrade could rename or drop the property**, and the
  union comes back without a build error. The trap names the property
  and the release row's listing line shows it at the next build; that
  is the only thing that would.
- **The jni CMake build still compiles `armeabi-v7a` (and x86)**; only
  packaging drops it. Build time does not change; that is expected,
  not a failure of the fix.
- **Step 5 could show an `armeabi-v7a/` directory** if some other route
  than the build-type filters adds one. The claim that fails is the
  diagnosis, and the trap must not be written on it: stop at step 5.
- **The debug build may be refused by the guard** (no row, D021);
  veto #6 already names the fallback.
