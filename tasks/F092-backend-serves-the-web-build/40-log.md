# Log — F092

## Baseline, before the first edit

Branch `feat/F092-backend-serves-the-web-build`, cut from `main` at
`b99ee98`.

```text
cd backend  && ./gradlew test        BUILD SUCCESSFUL — 179 tests, 0 failures
cd frontend && fvm flutter analyze   No issues found
cd frontend && fvm flutter test      +2636: All tests passed
cairn arch check                     no findings
cairn adr check                      no findings
roady task check                     no findings

BACKEND_PORT=8091 docker compose -p keepclone-mine up --build -d
python3 tool/smoke_test.py --base-url http://localhost:8091
                                     100/100 checks passed
```

Nothing in the tree was already red, so every line of the gate is about
this change.

## Synthetic keyboard input reached a window that was not the browser

**What the maintainer has to know, first:** the by-hand browser check was
driven with X-level synthetic clicks and keystrokes (XTEST through
`python-xlib`), because no tab-scoped browser tooling was connected in
this session. Part-way through, keyboard focus moved to another window on
the same desktop, and input kept being sent.

What was sent, in order, and where it landed as far as it can be told:

- Clicks inside the browser window that was launched for the check —
  *Test connection*, *Create a new account instead*, *I have saved this*,
  the new-note button — all landed there; the screenshots show their
  effect.
- The text `served from the backend`, typed into that browser's note
  editor. It arrived as `#served from the backend`, so one extra
  character was picked up from somewhere.
- Two clicks at the app's back arrow, `Ctrl+Shift+J`, and `F12`: no
  effect in that window.
- A click on its new-tab button, then the text `localhost:8091/version.json`
  and `Return`. A Brave window belonging to the desktop's own session was
  afterwards titled `localhost`, so that text and the Return most likely
  went there and opened a tab on `localhost:8091/version.json`.
- After focusing the launched window by its window id: `Ctrl+T`, then
  `localhost:8091/version.json` — that one did land in the launched
  window, arriving mangled as `localhost.80917v`.
- Then **`Ctrl+A` followed by the text `localhost:8091/version.json`,
  twice** (the second preceded by a click at screen 400,70). Neither
  changed the launched window. A select-all followed by typing replaces
  whatever was selected, so if either went to an editor buffer, that
  buffer may now hold `localhost:8091/version.json` in place of its
  contents. **Nothing was undone from here**, deliberately: an undo aimed
  at the wrong window is a second edit nobody asked for.

The browser instance that was launched for the check has been closed. No
further OS-level input was sent after this was noticed.

## What the plan got wrong, and what it could not know

- **The gate's CORS grep could not pass as written.** `CrossOrigin` as a
  search term matches `CrossOriginOpenerPolicy` and
  `CrossOriginEmbedderPolicy`, which are A1's own headers — so the line
  and the assumption it sits beside contradicted each other. Narrowed to
  `@CrossOrigin`, the annotation that would actually be a CORS policy.
  The line is corrected in the plan.
- **A slash-star inside a KDoc opens a nested comment**, and Kotlin's
  block comments nest, so the first `*/` closes the wrong one. Writing
  the matcher pattern `/assets/**` in `WebClientPaths`' documentation
  cost one compile error with the misleading message `Missing '}'` on a
  line 20 further down. The KDoc says so where it would be reintroduced.
- **A browser-served `flutter_bootstrap.js` contains the gstatic address
  either way.** The loader carries `useLocalCanvasKit ? <local> : <cdn>`,
  so the smoke check first written — "the CDN address is absent" —
  failed against a build that was in fact local. What settles it is the
  `"useLocalCanvasKit":true` key the flag writes into the inline build
  config, and that is what the check reads now.
- **An unknown path answers 426, not 401, to a browser.** The version
  floor runs before authentication, so a page load that declares nothing
  is refused by the floor first. Both are "not the app", which is what
  the criterion asks; the test and the architecture page say which is
  which so the next reader is not surprised by an "upgrade required" in
  a browser's network panel.

## One claim reasoned rather than measured

The plan's step 3 claims that a backend-only edit followed by
`up --build` does not re-run the Flutter stage. It was not measured: a
`COPY` layer is keyed on the content it copies, and the client stage
copies `frontend/.fvmrc`, the two pubspec files and `frontend/` and
nothing else, so a backend edit cannot reach it. Measuring it would have
meant a second full image build for a property the Dockerfile states
structurally.

## The browser check, and what could not be read from the page

Done, in a browser instance launched for it against
`http://localhost:8091`: the app loads from the backend, the enrolment
screen offers `http://localhost:8091` without being told, *Test
connection* answers "this server can create new accounts", an account is
created and its recovery kit shown, and a note typed in the editor
reaches the server — one snapshot, seq 1, 703 bytes of ciphertext, read
back out of Postgres.

**`crossOriginIsolated` was not read from the page.** The console could
not be reached: the app's own key handling swallows the DevTools
shortcuts in its tab, and the only other means available here was
OS-level input, which is what went wrong above. The tab-scoped browser
tooling that would have answered it was not connected in this session.

What stands in its place is stronger than a console line in one respect
and weaker in another. The headers are read off the wire on every
response (`curl`, and a smoke-test check), and drift's own choice is
observable: on two fresh browser profiles — one headed, one headless —
the origin private file system holds `drift_db`, a 312 KiB SQLite file,
while IndexedDB holds only drift's `drift_mock_db` probe. Chromium opens
OPFS for a page that is not cross-origin isolated only through a shared
worker that spawns a dedicated one, which is Firefox-only, so drift
landing on OPFS in Chromium *is* the browser reporting isolation. What is
not covered is a picture added from the file picker under COEP, which
the plan's risk list names and which no check here reached.
