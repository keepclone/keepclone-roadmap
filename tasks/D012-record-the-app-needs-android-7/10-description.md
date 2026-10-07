# Record that the app needs Android 7 or later

# Abstract

Nothing in the repository says which Android versions the app supports:
the oldest is Android 7 (API 24) because the Flutter tool forces it, and
the only text that argues about the oldest version is a comment in the
frozen old client, which goes when that tree is removed. A developer is
then left with a version setting that gives no reason, and no word that
Android 6 is out.

# Context

Flutter 3.41.9's tool rewrites any `minSdk` literal below 24 in the
app's Gradle file on every build — `gradle_utils.dart` carries
`minSdkVersionInt = 24`, `min_sdk_version_migration.dart` performs the
rewrite, and `buildGradleApp` runs it from its migrator list. `mobile/`
therefore ships `minSdk = flutter.minSdkVersion`, which is 24, and
Android 6 is out.

No ADR and no document names a product floor. The one place that argues
for 23 is a comment in `frontend/android/app/build.gradle` saying that
raising the floor "drops Android 6 devices, which is a product decision
and not a toolchain one" — and `F117` freezes that tree as a reference
the maintainer will remove (2026-09-22). When it goes, the reasoning goes
with it and only an unexplained `flutter.minSdkVersion`
is left.

`mobile/doc/architecture/android-build.md` already has the heading "The
Flutter tool rewrites a `minSdk` below 24 in this file", which is the
mechanism. What is missing is the product fact the mechanism forces.

Decided (preparation, 2026-10-07, open to veto in the plan): the fact
lives in `doc/prototype.md`, on its Android line. It is product scope,
and nothing was decided that an ADR could record: the floor follows
from Flutter (`ADR-0038`) and its pin (`ADR-0010`), and the maintainer
has made no call on Android 6 that a `preference` claim could carry.
The page names where the floor is set (`flutter.minSdkVersion`, from
the Flutter `mobile/.fvmrc` pins) and writes no Flutter version.

# Goal

The supported Android floor and the reason for it are written where a
product fact of this kind is looked for, so that it outlives `frontend/`.

# Acceptance Criteria

- The floor — Android 7.0 / API 24 — and its reason are recorded in one
  place at the repository root: either a short ADR refining `ADR-0010`,
  or `doc/prototype.md`. It says that Android 6 is out and that the
  Flutter tool, not a preference, sets the floor.
- `mobile/doc/architecture/android-build.md` links that record from the
  `minSdk` heading rather than restating it.
- No reader is left with `frontend/android/app/build.gradle`'s comment
  as the only argument; nothing in the new record depends on a path
  under `frontend/`.

# Evidence

- `F106`'s `40-log.md` and `50-result.md` — the rewrite was met during
  that task, which is why `mobile/` stopped writing a literal
- `mobile/doc/architecture/android-build.md`, "The Flutter tool
  rewrites a `minSdk` below 24 in this file"
- `mobile/android/app/build.gradle.kts` — `minSdk = flutter.minSdkVersion`
- `frontend/android/app/build.gradle` — the 23 comment, in the tree
  `F117` freezes
- `ADR-0010`, `doc/prototype.md` — the two candidate homes
