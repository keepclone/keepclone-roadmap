# Result

## Commit

```
fix(frontend): draw every screen with a font the app carries itself

A cold load of the web client fetched Roboto from Google. Flutter's web
engine ships no font and downloads the family from fonts.gstatic.com
unless the asset manifest already names one called Roboto, which
--no-web-resources-cdn never covered: a self-hosted install therefore
told a third party a client address on every first load, and a network
with no route out rendered with whatever the browser had.

The three upright weights now ship as assets, recorded with the release
and digest they came from, and the licence they carry is registered so
it travels inside the build as well as in the tree. Android and Linux
draw with the same faces, which is one drawing everywhere instead of
each platform's own.

Closes B036
```

## Summary

Roboto regular, medium and bold are bundled under `frontend/fonts/` and
declared in `pubspec.yaml`. That declaration is the whole mechanism: the
web engine looks for a family named exactly `Roboto` in
`FontManifest.json` and fetches one from Google only when it finds none.
A cold load now leaves the origin for nothing.

Where to look: `frontend/pubspec.yaml` for the declaration,
`frontend/doc/architecture/typography.md` for why the name is
load-bearing, and `frontend/test/bundled_fonts_test.dart` for the only
check that can see any of it without a browser.

## Changes

| File | What it now does |
|---|---|
| `frontend/fonts/Roboto-{Regular,Medium,Bold}.ttf` | The faces, byte-for-byte from the Roboto 3.016 release, unhinted static |
| `frontend/fonts/OFL.txt` | The licence they ship under, from the same tag |
| `frontend/fonts/fonts.lock` | Release, version and digest per file, and how to refresh them |
| `frontend/pubspec.yaml` | Declares family `Roboto` with the three weights, and `fonts/OFL.txt` as an asset |
| `frontend/lib/core/bundled_font_licence.dart` | Reads that asset back into `LicenseRegistry`, so the licence ships inside every build |
| `frontend/lib/main.dart` | Registers it at startup |
| `frontend/test/bundled_fonts_test.dart` | Fails when a face stops matching its digest, or when the declaration that ships it goes away |
| `frontend/doc/slices/app/meta.yml` | Owns the new test, beside the other top-level ones |
| `frontend/doc/architecture/typography.md` | New page: one bundled family, and the trap about the manifest name |
| `frontend/doc/architecture.md` | Its index row |
| `frontend/README.md` | The web build's "fetches nothing but its own origin", beside the pinned drift artefacts |
| `doc/toolbox.md` | The browser row said a cold load fetches Roboto; it now says what a cold load does ask for |
| `doc/security.md` | The Web bullet states the closed hole and the remaining one as fact rather than as a pending task |

## Tests

| Check | Result |
|---|---|
| `fvm flutter analyze` | no issues (baseline: no issues) |
| `fvm flutter test` | `+2649: All tests passed` (baseline `+2644`; the five new ones are this task's) |
| `fvm flutter build web --no-web-resources-cdn` | `FontManifest.json` carries `{"family":"Roboto"}` with the three weights, and the faces land in `build/web/assets/fonts/` |
| `cairn arch check` / `cairn adr check` / `roady task check` | no findings |
| Browser, own stack on `:9091` | Cold load: no `fonts.gstatic.com`, and the three faces fetched from the origin. Before the change the same log carried `fonts.gstatic.com/s/roboto/v32/…woff2` |

Build size: `build/web` 28,084,622 → 29,286,610 bytes, +1,201,988 (+1.15 MiB) — the three faces at ~390 KB each, the licence, and the manifest lines. Nothing else in the bundle moved.

**What was not checked, and why.** The plan asks for the notes list and
an open editor showing Latin text. This session may not create an account
or enter a passphrase, so it checked the sign-in screen instead — which
draws Latin text through the same font collection, resolved once at
startup before any screen exists. The request log therefore answers the
same question; the claim about the two later screens is not claimed.

## Documentation

`frontend/doc/architecture/typography.md` is new and carries the trap:
the family name in the asset manifest, not the theme, is what stops the
download, and `--no-web-resources-cdn` never covered it. `doc/toolbox.md`
and `doc/security.md` both named the fetch as present and now name what
is left — the engine's glyph fallback, which is emoji and non-Latin
scripts but also `→` and `☑`, both outside Roboto. The browser row also
gained what a cold load actually takes: a reload is answered by the
service worker's cache, so the check needs an origin the browser has
never seen.

Deliberately left alone: `lib/core/theme/app_theme.dart` names no family
and still does not; the manifest is what the engine reads, and a second
place deciding typography is a place to drift.

## Follow-up

- The glyph fallback is still a request to Google the first time a note
  draws a code point Roboto lacks. Bundling Noto for that is megabytes
  and was declined; it is now written down in three places rather than
  pending anywhere.
- Italic is drawn by slanting an upright face on every platform. On the
  web that was already true; on Android and Linux it is what changed
  when they stopped using the system's Roboto.
