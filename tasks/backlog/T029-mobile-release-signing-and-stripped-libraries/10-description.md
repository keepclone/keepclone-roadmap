# Sign mobile/'s release with a real key, and ship stripped libraries

# Abstract

`mobile/`'s release build signs with the debug keys and carries
unstripped native libraries, so what it produces is a release in name
only.

# Context

Two things were deliberately left at the baseline by `F106`, both
commented as such in `mobile/android/app/build.gradle.kts`:

```yaml
signing:
  release uses signingConfigs.getByName("debug") — enough for
  `flutter run --release` and the release checks, and not an APK
  anybody can install over an earlier one or publish
libraries:
  cargo-ndk writes the .so files with their symbols, and jniLibs/ holds
  5.1 MB and 4.7 MB against the 3.5 MB and 3.6 MB that reach the APK
```

Neither blocks the shell transition, which is why they are here and not
in `F100`'s chain. Both stand between the tree and a shippable build.

## Open question

Where the release key and its password come from. Nothing may be
committed; `ADR-0010` is where the project records what is pinned and
where, so the record of the arrangement belongs with it or beside it.
The mechanism — a properties file outside the checkout, an environment
variable, a keystore path — is the task-taker's to propose and the
maintainer's to accept.

## Widened, 2026-09-27: after `B180`

`B180` (ready, found in its preparation) changes what the APK packs
and renames the trap this task cites. Flutter's Gradle plugin adds
`armeabi-v7a`, `arm64-v8a` and `x86_64` to every build type's
`abiFilters`, and AGP takes the union with the app's own filter; `B180`
sets `disable-abi-filtering=true` in `mobile/android/gradle.properties`
so the app's filter is the only one, and rewrites the trap
"`--target-platform`, not `abiFilters`, decides what the APK carries"
under a heading stating the new claim (its plan, veto row 4 — e.g.
"Flutter's Gradle plugin widens `abiFilters`, and Gradle takes the
union"). So:

- the Evidence line below names the trap by its old heading; `B180`
  landed it (`4f4693cf`) as "Flutter's Gradle plugin widens
  `abiFilters`, and Gradle takes the union", anchor
  `mobile/doc/architecture/android-build.md#flutters-gradle-plugin-widens-abifilters-and-gradle-takes-the-union`;
- the stripping half is measured on the build `B180` leaves — the
  libraries that reach the APK, and the sizes, are `B180`'s APK's, not
  `F106`'s;
- `build.gradle.kts`'s signing block sits next to the `abiFilters`
  comment `B180` rewrites; this task leaves that comment as `B180`
  left it.

# Goal

A release build of `mobile/` is signed with a key that is not the debug
key and ships native libraries without their symbols, with no secret in
the repository and the arrangement written down.

# Acceptance Criteria

- The release build type reads a signing config from outside the
  repository, falls back with a clear message when it is absent, and
  nothing secret — key, password or keystore — is committed. Where the
  arrangement is pinned or recorded follows `ADR-0010`.
- The documented cross-build writes stripped `.so` files into
  `jniLibs/`, or `mobile/doc/architecture/android-build.md` says why it
  does not and what strips them instead.
- `mobile/doc/architecture/android-build.md` matches what the build now
  does; the comments in `mobile/android/app/build.gradle.kts` that call
  the debug signing deliberate are gone rather than left contradicting
  the code.

# Evidence

- `mobile/android/app/build.gradle.kts:106-111` —
  `signingConfig = signingConfigs.getByName("debug")` and the comment
  calling it temporary
- `F106`'s `50-result.md` and `40-log.md` — the measured library sizes,
  5.1/4.7 MB on disk against 3.5/3.6 MB in the APK
- `mobile/doc/architecture/android-build.md`, "The release build is the
  one that proves anything" and "`--target-platform`, not
  `abiFilters`, decides what the APK carries" (that trap's heading as
  it stood before `B180`)
- `B180`'s `30-plan.md` (veto row 4, the trap's rewrite; Boundaries:
  "T029 cites the trap's old heading"), 2026-09-27
- `ADR-0010` — where what is pinned, and where, is recorded
- `T025` — R8 for the same build, filed separately
