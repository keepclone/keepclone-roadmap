# Result — D012

## Commit

Committed on `doc/D012-record-the-app-needs-android-7` as `f759ff94`,
base `37bf1931`, under the permission the v2.1 lead passed on:

```text
doc(mobile): record that the app needs android 7 or later, and why

No page said which Android versions the app supports. The only text
arguing about the floor was a comment in frontend/, a frozen tree that
goes when it is removed. The product page now names Android 7.0 (API
24) as the floor, says the Flutter tool sets it rather than a choice,
and names the setting it follows; the build page's minSdk section
links there.

Closes D012
```

## Summary

The supported Android floor is recorded on the Android line of
`doc/prototype.md`, as a requirement in a sentence of its own, apart
from what was verified: Android 7.0 (API 24) or later, Android 6 out, set
by the Flutter tool and not by a preference. It names
`flutter.minSdkVersion` and the `mobile/.fvmrc` pin as where the number
comes from, and links the build page's `minSdk` section for the
mechanism. That section links back with one sentence. No ADR (V1).

## Acceptance Criteria

- **Floor and reason recorded in one root place.** `doc/prototype.md`
  lines 73-79 say "It needs Android 7.0 (API 24) or later, and Android 6
  is out. The Flutter tool sets that floor, not a preference".
  `git grep -E "API
  24|Android 6" 37bf1931 -- doc/prototype.md` finds nothing on the base.
- **The build page links the record without restating it.**
  `android-build.md:128-129`, under "The Flutter tool rewrites a `minSdk`
  below 24 in this file", links `../../../doc/prototype.md` and names no
  version. `git grep prototype.md 37bf1931 -- <that page>` finds nothing
  on the base.
- **No reliance on `frontend/`.** `grep -i frontend` over the diff
  against `37bf1931` finds nothing; the record stands without
  `frontend/android/app/build.gradle`'s comment.

## Changes

- `doc/prototype.md` — the Android line carries the floor, its reason,
  the setting it follows and a link to the mechanism.
- `mobile/doc/architecture/android-build.md` — one sentence under the
  `minSdk` trap heading, linking the product page.

## Tests

Docs only. `cairn adr check`, `cairn arch check`: no findings.
`cairn context mobile/doc/architecture/android-build.md
mobile/android/app/build.gradle.kts` still lists the `minSdk` trap, and
its "read next" anchor is the one the new link uses. History-narration
grep ("used to", "no longer", "now") over the diff: nothing.

## Documentation

Left alone: the pin table and "Flutter 3.41.9" in `android-build.md`
(V4, `D038`), the trap's `binds` and heading, the roadmap link in
`doc/prototype.md` (`D027`), and everything under `frontend/`.

## Follow-up

None.
