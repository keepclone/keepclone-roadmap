# Plan

## Stated assumptions

Forks this task does not settle. Execution follows the recommendation
unless the maintainer says otherwise; each carries what happens if not.

```yaml
A1_which_roboto_and_which_licence:
  fork: >-
    The description said "Apache-licensed". Roboto 2.x is Apache-2.0;
    the face Google ships today is Roboto 3 under OFL-1.1
    (googlefonts/roboto-3-classic, OFL.txt at tag v3.016). Both are
    libre and both are fine to bundle.
  recommend: >-
    Roboto v3.016, OFL-1.1. It is the drawing Android carries and the
    one fonts.gstatic.com serves the engine today, so bundling it is
    the smallest visible change; the description now says OFL.
  if_no: >-
    googlefonts/roboto v2.138 (Apache-2.0), same three weights, older
    shapes — a visible difference from the system face on Android.
  decided: >-
    yes, Roboto 3 under the OFL, on 2026-09-16 by the session driving the
    task on the maintainer's instruction; "Apache" in the description was
    that session's error.

A2_which_flavour_from_the_release:
  fork: >-
    The release zip carries the same three weights five ways, measured:
    web/static 157 KB each and 927 code points; android/static 356 KB /
    2821; unhinted/static 397 KB / 2796; hinted/static 464 KB / 2796.
    All four cover German, Greek, Cyrillic and Vietnamese.
  recommend: >-
    unhinted/static — CanvasKit, Android and Linux all rasterize
    without TrueType hints, so hint tables are bytes nobody reads, and
    the wider charset narrows the one hole this task leaves open: every
    code point the face lacks is a Noto fetch from Google. ~1.16 MB for
    the three.
  if_no: >-
    web/static, 471 KB for the three, at 927 code points — enough for
    this app's English and German, narrower than the face Android
    ships today.
  decided: >-
    yes, unhinted/static, on 2026-09-16 by the session driving the task.

A3_italic:
  fork: >-
    The description settles three upright faces. The editor has an
    italic control (markup_toolbar.dart), and with no italic face
    registered the family resolves italic to the upright one.
  recommend: >-
    Keep three. On the web nothing changes — the engine downloads only
    Roboto-Regular today, so italic is already drawn from an upright
    face; on Android and Linux it is a change, and the docs say so.
  if_no: >-
    Add Roboto-Italic / MediumItalic / BoldItalic from the same
    release, +~1.2 MB, with style: italic beside each weight.
  decided: >-
    yes, three uprights, on 2026-09-16 by the session driving the task;
    the engine synthesises italic from them, and the docs say so.

A4_a_check_that_can_fail_without_a_browser:
  fork: >-
    flutter test cannot see this property: widget tests do not load app
    fonts, and the manifest only exists after a web build. Deleting the
    fonts: section restores the Google fetch and nothing goes red.
  recommend: >-
    Mirror the precedent this repository already has for pinned binary
    artefacts — web/artefacts.lock plus test/web_artefacts_test.dart —
    as fonts/fonts.lock plus test/bundled_fonts_test.dart, hashing the
    bytes and asserting pubspec.yaml still declares family Roboto with
    the three assets.
  if_no: >-
    Ship the fonts with fonts/README.md carrying the same provenance
    and no test; the property is then only ever checked by hand.
  decided: >-
    yes, on 2026-09-16 by the session driving the task.

A5_does_the_licence_ship_to_the_browser:
  fork: >-
    OFL-1.1 asks that a copy of the licence travel with a redistributed
    copy of the font. Serving the TTFs to a browser is redistribution.
  recommend: >-
    fonts/OFL.txt in the repository only. Each TTF's name table already
    carries the copyright line and "This Font Software is licensed
    under the SIL Open Font License, Version 1.1" with its URL —
    verified in the file — so the bytes that reach a browser carry
    their own notice, and the build bundle ships no licence file for
    anything today.
  if_no: >-
    Declare fonts/OFL.txt under assets: as well, ~4 KB served at
    assets/fonts/OFL.txt.
  decided: >-
    in the repository, and registered with Flutter's LicenseRegistry from
    main.dart so the OFL text ships inside every build, which is what the
    licence asks of a distribution; on 2026-09-16 by the session driving
    the task. Half a dozen lines, and the plan's step 7 names it.
```

## Analysis

```yaml
what_the_app_asks_for:
  file: frontend/lib/core/theme/app_theme.dart
  fact: >-
    Names no font family at all — ThemeData's default Typography is what
    resolves Roboto on Android, Linux and a browser on either. So the
    family name is Flutter's default, not a line in this repository, and
    bundling under that exact name is what binds the two together.

what_makes_the_request:
  file: >-
    the pinned SDK (.fvmrc, 3.32.0),
    bin/cache/flutter_web_sdk/lib/_engine/engine/canvaskit/fonts.dart
  fact: >-
    SkiaFontCollection.loadAssetFonts walks FontManifest.json, sets
    loadedRoboto when a family is named Roboto, and only if it is not
    set downloads _robotoUrl — configuration.fontFallbackBaseUrl
    ('https://fonts.gstatic.com/s/') + 'roboto/v32/…woff2'. That
    condition is the whole mechanism this task uses.

what_stays:
  file: .../lib/_engine/engine/font_fallbacks.dart
  fact: >-
    A code point no registered face covers is fetched from the same
    host by the fallback manager. Measured on the candidate faces: U+2192
    (→) and U+2611 (☑) are outside Roboto, so the hole is not only emoji
    and CJK. The docs must say that, not "emoji".

pubspec_today:
  file: frontend/pubspec.yaml
  fact: >-
    uses-material-design: true and nothing else under flutter: — the
    assets: and fonts: blocks are the template's comments. No assets
    directory exists in the tree.

precedent_for_a_pinned_binary:
  files: frontend/web/artefacts.lock, frontend/test/web_artefacts_test.dart
  fact: >-
    A committed release artefact is recorded with package, version,
    release and sha256, and a VM test hashes the bytes against it. Same
    shape, different subject; reuse the shape, not the file. It is also
    what ADR-0010 asks for, which cairn names as binding pubspec.yaml:
    what the build depends on is pinned inside the repository.

where_the_new_files_sit:
  fact: >-
    cairn context frontend/pubspec.yaml reports the path as outside
    every slice registry, so frontend/fonts/ and the new test cross no
    slice boundary and arch check has nothing to say about them.

how_it_is_served:
  files: frontend/Dockerfile, frontend/nginx.conf
  fact: >-
    The image builds with --no-web-resources-cdn and copies build/web
    into nginx; declared assets land under build/web/assets/. Fonts are
    a same-origin subresource, which require-corp allows, and nginx
    sends Cache-Control: no-cache for everything.
```

## Implementation strategy

Three static TTFs committed under `frontend/fonts/`, a `fonts:` entry
naming the family `Roboto` with weights 400/500/700, the licence and a
provenance record beside them, and a test that hashes the bytes and
reads the manifest declaration back out of `pubspec.yaml`.

Source, pinned and verified while preparing this plan:

```sh
curl -sL -o roboto.zip \
  https://github.com/googlefonts/roboto-3-classic/releases/download/v3.016/Roboto_v3.016.zip
# sha256 of the zip as fetched on 2026-09-16:
#   1653dbe12f248da8fb0b9920db7b9496cd677ed3981154f6f15285c8bd4e334f
unzip -j roboto.zip 'unhinted/static/Roboto-Regular.ttf' \
  'unhinted/static/Roboto-Medium.ttf' 'unhinted/static/Roboto-Bold.ttf' \
  -d frontend/fonts
curl -sL -o frontend/fonts/OFL.txt \
  https://raw.githubusercontent.com/googlefonts/roboto-3-classic/v3.016/OFL.txt
sha256sum frontend/fonts/*
```

Expected hashes (A2's recommendation; the executor verifies rather than
trusts, and records these in `fonts/fonts.lock`):

```text
39548fd9d6250717a5fcfe00b1b0ade234c1f5be8a40818c37e995c13c844df1  Roboto-Regular.ttf
663bedb17df44144ea2ccf4c3a3c1853547bcfed2395ad29904502ea92c74bcb  Roboto-Medium.ttf
15216b8c5fd9ccfe4ecfc316eb8038ecb556814cea2f1eabda4c9d41e434becb  Roboto-Bold.ttf
061402327a96aadb0bfb694a960ed289ecd38d383e396243831ab81feb109c41  OFL.txt
```

The pubspec entry, and nothing else in it:

```yaml
  fonts:
    - family: Roboto
      fonts:
        - asset: fonts/Roboto-Regular.ttf
          weight: 400
        - asset: fonts/Roboto-Medium.ttf
          weight: 500
        - asset: fonts/Roboto-Bold.ttf
          weight: 700
```

Shapes rejected on the way:

| Shape | Why not |
|---|---|
| `google_fonts` package | Its default is the fetch being removed; its asset mode needs the same three files anyway, plus a dependency |
| woff2 instead of ttf | CanvasKit parses a face with `MakeFreeTypeFaceFromData`, which does not read woff2, and Android and Linux need ttf regardless |
| One variable `Roboto[wdth,wght].ttf` | A pubspec `weight:` does not drive the `wght` axis; every call site would need a `FontVariation` |
| Subsetting the faces here | A build step and a dependency to save ~700 KB, and every code point dropped becomes a Google fetch |
| Naming the family in `app_theme.dart` | Changes nothing: the engine's check is on the manifest, and a second place deciding typography is a place to drift |

## Files to modify

| File | Why |
|---|---|
| `frontend/fonts/Roboto-{Regular,Medium,Bold}.ttf` | new; the faces themselves, byte-for-byte from the release |
| `frontend/fonts/OFL.txt` | new; the licence, beside them |
| `frontend/fonts/fonts.lock` | new; release, version and sha256 per file — what the test hashes against |
| `frontend/pubspec.yaml` | the `fonts:` entry that puts the family in `FontManifest.json` |
| `frontend/test/bundled_fonts_test.dart` | new; the only thing in `flutter test` that can see this |
| `frontend/doc/architecture/typography.md` | new; the subject page for the trap — a family named `Roboto` in the manifest is what stops the download |
| `frontend/doc/architecture.md` | its index row |
| `frontend/README.md` | the web-build section names `web/artefacts.lock`; it gains the fonts beside it |
| `doc/toolbox.md` | the browser row's "One thing does" paragraph is now false |
| `doc/security.md` | the Web bullet's "B036 bundles the font" becomes what is true |

## Task checklist

1. **Baseline before the first edit.** Bring up a stack of your own,
   cold-load the served app in the browser, and record that the request
   log shows `fonts.gstatic.com`. A check that cannot fail proves
   nothing, and this is the one step that shows it can.
2. Fetch the release and the licence, verify the four hashes above,
   place the files under `frontend/fonts/`, write `fonts.lock`.
3. Add the `fonts:` entry to `pubspec.yaml`.
4. Write `test/bundled_fonts_test.dart`: the bytes still hash to what
   `fonts.lock` records, the record names the release its version came
   from, and `pubspec.yaml` still declares family `Roboto` with those
   three assets.
5. Build the web client and confirm the manifest carries the family and
   the three faces landed; record the size delta for the result.
6. Rebuild your own stack and cold-load it again: the request log shows
   the app's origin and the API's origin and no other host, with the
   notes list and an open editor showing Latin text. Look at italic
   text while you are there (A3).
7. Documentation: the trap and its page, the toolbox browser row, the
   security Web bullet, the frontend README. Each says what is true
   after the change, and names the fallback fetch — by glyph, not by
   "emoji" — as what remains.
8. `analyze`, `test`, then take your stack down with `-v`.

## Boundaries

```yaml
lib/core/theme/app_theme.dart:
  rule: do not touch
  why: >-
    The family stays unnamed. The engine's condition is on the manifest;
    naming it here adds a second place typography is decided and changes
    no request.

frontend/web/artefacts.lock, web/sqlite3.wasm, web/drift_worker.js,
test/web_artefacts_test.dart:
  rule: do not touch
  why: a different subject's pinning record; copy the shape, not the file

the font files:
  rule: commit them byte-for-byte, no subsetting, renaming or re-compressing
  why: >-
    the name table is what carries the OFL notice to a browser, and the
    recorded sha256 is what the test hashes

pubspec.yaml:
  rule: >-
    the fonts: entry only — no new dependency, and no assets: block
    unless A5 is answered the other way
  why: >-
    google_fonts is the fetch being removed; anything else here is
    another task's scope

the renderer and the image:
  rule: >-
    --no-web-resources-cdn, nginx.conf's three headers, the compose
    ports and the Dockerfile stages all stay as they are
  why: settled by ADR-0037 r3/r4 and F092/F095; this task adds an asset

the shared stack on :8080 / :9090:
  rule: never rebuilt, never brought down
  why: machine-wide, and every other worktree is running against it

the glyph fallback:
  rule: >-
    do not bundle Noto, emoji or CJK faces, and do not set
    fontFallbackBaseUrl
  why: stated out of scope in the description; the docs record it instead
```

## Definition of done

Mechanical, and each line is about this change:

```sh
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # green, bundled_fonts_test included
cd frontend && fvm flutter build web --no-web-resources-cdn
grep -o '"family": *"Roboto"' frontend/build/web/assets/FontManifest.json
ls frontend/build/web/assets/fonts/         # the three faces and nothing else
du -sh frontend/build/web                   # against the baseline from step 1
```

Claims that need a browser, proven through the Chrome extension by tab
id — `tabs_context_mcp` first, `read_network_requests` for the log, and
no operating-system-level input at any point:

- the baseline log, taken before the change, names `fonts.gstatic.com`;
- after it, a cold load's log names the app's origin and the API's
  origin and no third host, while the notes list and an open editor show
  Latin text;
- the size delta of `build/web` is written into `50-result.md`.

Claims about the documentation:

- `doc/toolbox.md`'s browser row no longer says a cold load fetches
  Roboto, and says instead what a cold load does ask for;
- `doc/security.md`'s Web bullet states the closed hole and the
  remaining one as fact rather than as `B036` pending;
- `frontend/doc/architecture/typography.md` carries the trap, bound to
  `frontend/pubspec.yaml`, `frontend/fonts/**` and
  `frontend/lib/core/theme/**`, so `cairn context frontend/pubspec.yaml`
  hands it to the next reader.

## Risks

| Risk | What would show it |
|---|---|
| The request log cannot see a fetch the browser served from cache, so the "after" log is silent for the wrong reason | Step 1's baseline: if the log does not name the host *before* the change, the check is blind and nothing after it counts |
| The family name is the entire mechanism — `roboto`, `Roboto Flex` or a typo leaves the fetch in place | The manifest grep and the pubspec assertion in `bundled_fonts_test.dart`; no other test moves |
| A weight the app asks for and the bundle lacks (one `FontWeight.w600` in `lib/`) resolves to a neighbour | Nothing fetches — Skia picks the nearest registered face — but the editor's heading weight is worth a look in step 6 |
| Android and Linux quietly change typeface, which is intended but not yet written anywhere a user-facing doc mentions | Step 7's typography page says it in one line |
| `flutter test` is unaffected by app fonts, so a regression here is invisible to the suite | A4's test is the only guard; if A4 is declined, say so in `50-result.md` |
