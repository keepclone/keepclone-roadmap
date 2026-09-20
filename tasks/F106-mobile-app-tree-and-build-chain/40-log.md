# Log

## Baseline, before the first edit

Run in a fresh worktree of `main` (`288c635`).

```yaml
cd core && cargo test:            green
cairn arch check:                 exit 0, 10 `notice: unused` findings
                                  (pre-existing, all in core/doc/slices/)
cairn adr check:                  no findings
git status --porcelain:           clean
df -h /:                          135 GB free
cd frontend && fvm flutter analyze:
  first run:  2783 errors — `frontend/lib/_gen/**` had never been
              generated in this worktree. The tree is `.gitignore`d, so
              regenerating it is not part of the change.
  after `cd frontend && fvm dart run build_runner build`:
              "No issues found!"  ← the real baseline
```

## What the plan got wrong

### `minSdk 23` cannot be held in `mobile/android/app/build.gradle.kts`

Checklist step 2 asks for `minSdk 23` with `frontend/`'s comment. The
literal was written, and the first `fvm flutter build apk` printed
`Upgrading build.gradle.kts` and **rewrote the file on disk** to
`minSdk = flutter.minSdkVersion`.

It is not a one-off. `flutter_tools`'
`lib/src/android/migrations/min_sdk_version_migration.dart` runs on every
build and replaces any literal matching
`minSdk(Version)?\s*=\s*(1[6789]|2[0123])` with exactly that expression
(`lib/src/android/gradle_utils.dart`, `tooOldMinSdkVersionEqualsMatch`).
`FlutterExtension.minSdkVersion` is 24 on Flutter 3.41.9, and
`DependencyVersionChecker` errors below 23 and warns below 24.

**The floor is therefore 24, and Android 6 is out.** That is a product
change nobody asked for; `50-result.md` calls it out. `frontend/`'s
Groovy `minSdk = 23` matches the same regex and would be rewritten the
same way on its next build — a follow-up, not touched here.

### R8 is *on* by default in a Flutter release build

The Boundary says "No R8, no ProGuard. `isMinifyEnabled` keeps its
default." Those two sentences contradict each other here: Flutter's own
Gradle plugin sets `isMinifyEnabled = true` on the `release` build type
(`FlutterPlugin.kt:264`), so keeping the default *is* turning R8 on.

It was not a theoretical problem. With R8 on, the release APK's
`classes.dex` was 526 KB and carried **no**
`org.rustls.platformverifier.*` class — the AAR resolved, Gradle
transformed it to dex, and R8 removed it, because it is only ever
reached from JNI. `init_with_env` still returned 0 and every handshake
failed with `Trust anchor for certification path not found`. This is
U007's drafted keep rule, needed a task earlier than the plan expected.

Resolved the way that keeps the Boundary's *decision* ("no R8, no
ProGuard; the keep rule belongs to the task that turns R8 on") rather
than its description of the default: the release build type sets
`isMinifyEnabled = false` and `isShrinkResources = false`, with the
reason in a comment and a trap on
`mobile/doc/architecture/android-build.md`. No `proguard-rules.pro` is
written. Gate 3's line
`git grep 'isMinifyEnabled\|proguard' -- mobile | wc -l # 0` consequently
reads 4 rather than 0; what it was asking about is still true.

### The APK carried a third ABI nobody built the core for

`fvm flutter build apk --release` produced an APK with an `armeabi-v7a`
directory holding Flutter's engine and **no** `libkeepclone_flutter.so`.
`ndk { abiFilters }` governs only what Gradle packs out of `jniLibs/`;
Flutter adds its own libraries for every platform it was asked to build.
`--target-platform android-arm64,android-x64` is what makes the two
halves agree, and it is now in every `doc/toolbox.md` row, in
`mobile/doc/architecture/android-build.md`, and a trap.

### `jni` 0.22's native-method signature is not `JNIEnv`

The plan quotes U007's `init_with_env(&mut env, context)` from a
`JNIEnv` first argument. In `jni` 0.22 a native method takes
`EnvUnowned<'caller>` and reaches an `&mut Env` through
`with_env(|env| …)`, which also catches a panic that would otherwise
unwind into the JVM. `rustls-platform-verifier` 0.7.0's `init_with_env`
takes `&mut Env`, so the direct call does not compile.

### `mobile/doc/` was not a scanned root for traps

The plan places three traps on
`mobile/doc/architecture/android-build.md`, and
`doc/architecture/traps/schema.yml`'s `scanned.roots` listed only
`doc/`, `frontend/doc/`, `backend/doc/`, `core/doc/`. `cairn arch check`
reported all three as "surfaced by nothing". `mobile/doc/` added to that
list.

### The user CA store on API 36 is not `/data/misc/keychain/`

Only relevant to taking the measurement again. A CA pushed to
`/data/misc/keychain/cacerts-added/<hash>.0` — with the right owner,
mode and SELinux label, and no `avc` denial anywhere — is read by
nothing on API 36. The same file at
`/data/misc/user/0/cacerts-added/<hash>.0` is honoured immediately, with
no reboot and no framework restart. The A/B in `50-result.md` is against
that path. This is a harness fact, not a product one: a person
installing a CA through Settings lands in the right place.

## Decisions taken beyond the plan

- **`doc/adr/0010`'s `binds` gains `mobile/.fvmrc` and
  `mobile/pubspec.yaml`, and `doc/adr/0038`'s gains `mobile/lib/**` and
  `mobile/doc/architecture.md`.** The plan asked only for the moved
  package's path. A pin file that no record binds is a pin
  `cairn adr for` cannot find, and ADR-0038 is the record that says there
  is a Flutter shell at all. ADR-0042's `binds` is left exactly as it is,
  as its Boundary requires.
- **The moved package's `README.md` was edited**, against checklist step
  4's "change nothing inside it". Its first paragraph said the package
  lives under `frontend/` "because `fvm` runs only there", which the move
  makes false. Nothing else in the package changed; the generated Dart
  and `flutter_rust_bridge.yaml` are byte-identical, which
  `git diff main` confirms as a 100 %-similarity rename.
- **Three traps beyond the plan's table**, all on
  `mobile/doc/architecture/android-build.md`: the R8 default, the
  `minSdk` rewrite, and `--target-platform` against `abiFilters`. Each
  cost hours to find and each is a thing someone who does not know it
  would get wrong.
- **`mobile/README.md` exists.** `flutter create` writes one; leaving the
  template's "A new Flutter project" in the tree was worse than replacing
  it with four true paragraphs.
- **The cleartext measurement used port 8081**, not 8080: the
  machine-wide stack holds 8080, and the plan's boundary says nothing
  machine-wide is touched.

## The probe

Built, used, and removed as `3a` requires. The patch that re-adds it is
`41-measurement-probe.patch` beside this file; the binding crate's
manifest is back to the facade plus the Android-only `jni` and
`rustls-platform-verifier`, and `core/Cargo.lock` carries nothing the
probe pulled in.

One thing the probe needed that `3a` did not anticipate: `NativeHttp`
maps every failure to `Unreachable`, which is right for the engine and
useless for a measurement. Until `android_logger` and a bare `reqwest`
call were added beside it, the only fact available was "-1", and the
difference between "the AAR is missing", "the CA is in the wrong place"
and "the socket never opened" is the whole of the measurement. The
patch keeps that half.

## Follow-ups

- **`mobile/packages/keepclone_core`'s vector test is red on `main`, and
  was before this branch.** `_schemaVersion` is 2 and the storage crate's
  `LATEST_VERSION` is 5 — `ed85f0b` added migrations and did not move the
  constant. The file is byte-identical to `main`'s and the storage crate
  is untouched here. One-line fix, somebody's task.
- **`frontend/android/app/build.gradle` will be rewritten by the next
  `flutter build` in `frontend/`**, for the same `minSdk` migration
  reason as above. Harmless while nobody builds it; `F117` deletes the
  tree anyway.
- **The `.so` files `cargo ndk` writes are not stripped** (5.1 MB and
  4.7 MB on disk). AGP strips them when it packs the APK — 3.5 MB and
  3.6 MB in `app-release.apk` — so nothing ships oversized, but a
  developer reading `jniLibs/` sees the wrong number.
- **R8 is off, and the keep rule is still untested.** The task that turns
  it on needs `-keep, includedescriptorclasses class
  org.rustls.platformverifier.**` and a re-run of the user-CA
  measurement, because that is the check R8 breaks.
