# Execution log

## Baseline, before the first edit

Taken on the branch as cut, with a stack of this session's own on
`:9091` / `:8091`:

- `fvm flutter analyze` — no issues.
- `fvm flutter test` — `+2644: All tests passed`.
- The browser request log for a cold load listed
  `https://fonts.gstatic.com/s/roboto/v32/KFOmCnqEu92Fr1Me4GZLCzYlKw.woff2`
  → 200, the exact URL the engine's `canvaskit/fonts.dart` builds. So the
  check can fail, which is the only thing the baseline was for.

## The plan did not carry A5's third answer

`A5` was settled as neither of the two the plan offered: the licence sits
in the repository **and** is registered with `LicenseRegistry` so it ships
inside every build. That needs the OFL text to be readable at runtime, so
`pubspec.yaml` gets an `assets:` entry as well — which the plan's
Boundaries allowed only "if A5 is answered the other way", and its Files
to modify listed neither `lib/main.dart` nor a file to register from.
Implemented as decided, with `lib/core/bundled_font_licence.dart` as the
half-dozen lines the decision names; recorded here rather than silently,
because the plan's file list is what a reviewer diffs against.

## The browser check ran on the sign-in screen only

The plan asks for the notes list and an open editor. This session may not
create an account or type a passphrase, so neither screen can be reached.
The sign-in screen draws Latin text through the same font collection —
the engine resolves the family once, at startup, before any screen exists
— so what the request log says about it is what it would say about the
list. Recorded as checked there, and the claim about the two later
screens is not claimed.

## A reload of the same origin showed the old build, font and all

After the image was rebuilt, the request log for `localhost:9091` still
carried the gstatic fetch and no Roboto from the origin — the build
registers a service worker, and the second visit was answered from its
cache, asset manifest included. Nothing about the change was wrong; the
check was reading the previous build. Loading `[::1]:9091`, an origin the
browser had never seen, gave the deployment's own log.

That cost a wrong conclusion for a few minutes, and the browser row in
`doc/toolbox.md` now says it, because every future check of "what left
the origin" walks into it.
