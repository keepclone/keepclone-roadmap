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

## Review round 1 (on 85bd191a)

Fresh reviewer, isolated worktree detached at 85bd191a; no device work.

### Diagnosis, re-derived

```yaml
flutter: 3.41.9 (mobile/.fvmrc)
dir:     packages/flutter_tools/gradle/src/main/kotlin/
FlutterPlugin.kt:
  46:      override fun apply(project) — the block below runs inside it
  139:     splits-per-abi on -> splits.abi instead; else:
  169:     if (!shouldProjectDisableAbiFiltering(project))
  170-177: buildTypes.forEach { ndk.abiFilters.clear(); add each of
           DEFAULT_PLATFORMS }  (only debug and release exist here)
  251-252: create("profile") { initWith(getByName("debug")) } — after
           the forEach, so profile copies debug's filter (the three
           without the property, empty with it)
FlutterPluginUtils.kt:
  39:      PROP_DISABLE_ABI_FILTERING = "disable-abi-filtering"
  209:     shouldProjectDisableAbiFiltering = project.hasProperty(...)
           -> presence only; any value, `false` included, switches the
           plugin's filter off. The gradle.properties comment and the
           trap are right.
FlutterPluginConstants.kt:46-51: DEFAULT_PLATFORMS = arm32, arm64, x86_64
union: not re-read in AGP; the mutation below shows it (defaultConfig
  names arm64-v8a, x86_64 and the APK still packs armeabi-v7a)
```

The plugin's own comment ("If the user has specified abiFilters in
their build.gradle file, those settings will take precedence") is
false under AGP's union — which is the whole bug; nothing to do here.

### Load-bearing mutation (release, toolbox rows, cargo ndk row first)

```yaml
disable-abi-filtering line deleted:
  lib/arm64-v8a: libapp, libdartjni, libflutter, libkeepclone_flutter
  lib/x86_64:    libapp, libdartjni, libflutter, libkeepclone_flutter
  lib/armeabi-v7a/libdartjni.so    # back, alone
line restored (git checkout), rebuilt:
  lib/arm64-v8a: libapp, libdartjni, libflutter, libkeepclone_flutter
  lib/x86_64:    libapp, libdartjni, libflutter, libkeepclone_flutter
  grep -c '^lib/armeabi-v7a/': 0
```

The property is what removes the slice; the fix is not coincidental.

### Boundaries

All held: no pubspec/lock change; one filter mechanism (no packaging
excludes, no splits, no build-type filters); `--target-platform` kept
in toolbox.md:784 and :962, golden_path_check.py:545 and "Running it"
(android-build.md:254); build.gradle.kts changes the comment over
`ndk {}` only; no debug row; no ADR, core or frontend file.

### Docs

- Trap: heading states the claim, `trap:` block binds build.gradle.kts
  and gradle.properties, prose follows — matches traps/schema.yml.
  `cairn context mobile/android/gradle.properties` hands it out (with
  D038 and T029 beside it).
- Trap, Gradle comment, gradle.properties comment and toolbox
  paragraph tell one mechanism (plugin adds three to every build type,
  union, property switches it off, presence-only).
- Debug caveat checked: keepclone-dcb097b-debug.apk has no libapp.so
  and carries `assets/flutter_assets/kernel_blob.bin`.
- No added line over 80 columns.

### Defects

None in the change.

### Doc nits (narration, against CLAUDE.md "never narrate the change")

1. android-build.md:166 — "it no longer decides what the APK carries"
   narrates. Say what it does: "it does not decide what the APK
   carries; without it Flutter still compiles …".
2. android-build.md, the jni sentence — "`jni`, which
   `path_provider_android` pulls in, did, and the APK carried
   `lib/armeabi-v7a/libdartjni.so` and nothing else" tells history.
   Present-tense counterfactual: "`jni` … does, and without the
   property the APK carries …".
3. android-build.md, end of the tell — "a directory holding a single
   library is the case this trap was written from" narrates origin;
   "… is the plugin case above".
4. toolbox.md:766 — "installs on a 32-bit phone": a 64-bit phone
   with 32-bit support picks arm64-v8a; say "32-bit-only phone" as the
   trap does.

### Verdict

accept after fixes: 4, 3, 2, 1 (one-line doc wording each; no rebuild
needed).

### Findings to file

None new. T029's stale citation of the old heading and D038 (the
property on the Flutter-upgrade checklist) are already in
50-result.md's follow-ups, and D038 is on the board.

Rebased by the lead onto 818122d7 (888525a4, then the doc commit) and the four review wordings amended into the doc commit; accepted at the tip named by `git log -1` on the branch at that moment.
Tip at accept: 4f4693cf.
