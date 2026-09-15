# Bundle Roboto so a web load asks Google for nothing

# Abstract

A cold load of the web client fetches Roboto from Google, on a
self-hosted install

# Context

Flutter's web renderer draws text itself and ships no fonts. The
Material theme's default family is Roboto, and nothing in this app
bundles it, so on the web the engine downloads it from
`fonts.gstatic.com` on the first load. `--no-web-resources-cdn` (F092,
F095) governs only where the renderer itself comes from, not the fonts
it then fetches. Found by `F095`'s browser check; `doc/toolbox.md`'s
browser row and `doc/security.md` say so today.

Why it matters here: a self-hosted install sends a request to Google on
every cold load, which puts a third party into a threat model that
otherwise ends at the host, and on a network with no internet the font
never arrives.

The fix: bundle Roboto as an asset. Three weights of the Apache-licensed
TTF (regular, medium, bold) under `frontend/fonts/`, a `fonts:` entry in
`pubspec.yaml` naming the family `Roboto`, and nothing else, because the
theme already names that family. Every platform then uses the bundled
face; Android and Linux stop using the system's, which is the same
design.

What this does not close, stated rather than pending: the engine's
fallback for glyphs Roboto lacks, emoji and non-Latin scripts, is also
fetched from Google when such a glyph is drawn. Bundling those is
megabytes and is not asked for. The docs say it stays.

# Goal

A cold load of the web client makes no request to another host, and text
in Roboto renders identically on every platform.

# Acceptance Criteria

- Roboto regular, medium and bold are assets, with their licence file
  beside them, and `pubspec.yaml` declares the family.
- A cold load of the served web client, watched in the browser's request
  log, fetches nothing from `fonts.gstatic.com` or any other host while
  the notes list and the editor show Latin text.
- `doc/toolbox.md`'s browser row and `doc/security.md` say a cold load
  asks no other host, and name the glyph fallback as the one request
  that remains when a glyph outside Roboto is drawn.
- `fvm flutter analyze` and `fvm flutter test` stay clean; the web build
  size change is recorded in the result.

# Evidence

- `F095`'s 50-result.md, Follow-up
- `doc/security.md`, the Web bullet under what protects the local
  database, which names the fetch
- `frontend/pubspec.yaml`, no `fonts:` section today
