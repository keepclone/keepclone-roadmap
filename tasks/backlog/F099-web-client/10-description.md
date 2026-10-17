# Build the web client over the core

# Abstract

A web page over the core in a worker: React, URLs, one editable body as
the input layer, the grid laid out as Keep lays it out, installable.

# Context

ADR-0038 makes the browser a DOM client and the desktop that page
installed. The shell is thin by construction: React with Vite in
TypeScript, a single-page app with a router from the first screen, a PWA
manifest and a service worker for the shell's own assets only (the outbox
is the core's; ADR-0037's rejection of a service-worker outbox stands).
The core runs in a Web Worker and the page talks to it by messages;
storage and crypto never touch the main thread.

What the shell does: render the projections the core hands it (the notes
grid in windows as the user scrolls, one editor session, the trash, the
sync status, the review of a copy) and send back commands. The editor's input
layer is one editable element over the note's body, whose edits map to
core operations while the core's state renders back (ADR-0039 r7, r12).
Since ADR-0039's 2026-09-16 revision the body is one text with per-line
attributes rather than a list of blocks; this description named
ProseMirror when the model was blocks. The grid is laid out the way
Keep lays it out on a wide screen, which is what F093 gathered:

- fixed-width columns, as many as fit; a list-view toggle to one column
- a rail on the left (Notes, labels, Archive, Trash) that stays open wide
  and collapses narrow
- search in the top bar
- an inline "Take a note…" composer at the top of the grid
- a note opens as a centred dialog over the dimmed grid and closes back
  into its card

Everything ADR-0037 kept about a browser applies: no keychain, the token
and keyring in origin storage under a WebCrypto key; a wiped origin is a
new device; a closing tab held while work is undelivered; the web image
beside the backend's, joined by two variables and one allowed origin.

The Flutter shell (F100) runs first and shapes the facade, which this
task may move. What limits the moving is F100's contract that the core's
application API is message-shaped — plain data, ids and windows, one
event enum — because this shell reaches the core by `postMessage`; U010
drives F100's first slice through a worker to check it. The core tasks
under F100 are this task's too and are built once: the application API
(F100's unit 2), the account's lifecycle (F103) and a note's pictures
(F104). The layout here comes from Keep's own web client — what
F093 gathered — and the core's behaviour is read from the core's own
pages, so a phone shell already running must not anchor the web client
to phone shapes.

## Open questions

- Which of Keep's five wide-screen surfaces come first and in what order;
  F093's open questions, now this task's.
- Whether the list/grid toggle on a narrow browser mirrors the phone's.
- Keyboard behaviour: Escape closes the note, what focus does, shortcuts
  for marks.
- Whether ProseMirror still earns its place over one text with per-line
  attributes, or a plain contenteditable with the core's operations is
  enough; and the mapping's granularity either way.
- Whether the web image's nginx serves the PWA's manifest and service
  worker with the isolation headers unchanged.

## Left by F101 and F098

- **The copy notice needs a screen.** A device back after the ninety-day
  horizon keeps its unsynced note edits as a copy and raises a notice;
  no shell renders it yet.
- **`bootstrap` is the call a freshly enrolled device makes**: it finds
  the labels and devices records through the settings before it pulls.
- **The facade may be reshaped** for this shell; F101 and F098 built it
  for tests, not for a UI. F100's map says which core task shapes what.
- **The browser needs its own HTTP adapter.** The core's `Account` builds
  natively only, because `reqwest` cannot run in a Web Worker; a
  `fetch`-based adapter behind the same `Http` port is this task's.
- **That adapter owes the same bounds as the native one (B144).** It
  reads the phase that carries a picture off `Request::carries` and the
  figures from `RequestBounds::default()` beside the port, and enforces
  them with an `AbortController`: the headers phase ends when `fetch()`
  resolves, the body phase is the `arrayBuffer()` read. An expired bound
  is `Unreachable::BeforeHeaders` or `AfterHeaders` by which phase it
  was. `fetch` cannot separate connecting from waiting for the headers,
  so there is no connect bound to enforce: a browser upload to a dead
  route waits the full picture-phase bound (2 min) before it is
  `Unreachable`. `core/doc/architecture/sync.md` ("Every request is
  bounded by phase") says why the bounds exist.

## What U010 measured for this task

`U010` drove `F100`'s first slice through a Web Worker and confirmed the
message-shaped contract crosses unchanged. Three things it found are
this task's, in its own words:

**A browser `Clock` is part of this task, alongside the `fetch`
adapter.** `keepclone_sync::Clock` is a port the account takes by value,
and the facade's `SystemClock` calls `SystemTime::now()`, which compiles
for `wasm32-unknown-unknown` and panics when called. A browser build that
takes the default is green and dead. F099 supplies `Date.now()` behind
that port and hands it to `Account::open_with` by name.

**Deleting `Account`'s default type parameters is part of it too.**
`Account<H: Http = NativeHttp, C: Clock = SystemClock>` is the only
reason the type declaration has to fork per target, and the defaults are
what let a browser build reach `SystemClock` by accident. Deleting them
makes every caller name its ports; it reaches the facade's own tests,
which is why U010 could not do it.

**Budget 3 MB of Loro.** The shipped wasm bundle carries none today — the
linker drops what no export reaches — and gains 2986 KiB of code
(1733 KiB -> 5049 KiB after `wasm-opt`, 551 KiB -> 1389 KiB brotli) the
moment a browser caller reaches the account. The trap on
`core/doc/architecture/bindings.md` has the measurement.

Two more things `U010` settled that this task consumes rather than
decides: `tsify-next` for the binding's types, so the `.d.ts` is an
output of the ordinary `wasm-pack` build and a field renamed in Rust is a
TypeScript error; and that the page needs no actor — the worker is the
thread, a mailbox is the queue, the envelope's id is the reply channel,
and no async runtime is linked into the wasm build.

**The keystroke cost is a blocker, not a margin note.** The same `edit`
costs 0.33 ms natively and 10-30 ms in a browser, because the core writes
the whole document on every operation. A shell sending one command per
keystroke drops frames, and no work on the boundary changes it. `T024`
fixes it and this task depends on it.

**Its first unit is Phase 3 of the sync redesign** (the maintainer's
decisions of 2026-09-26; `doc/design-notes/2026-09-26-sync-off-the-command-path.md`):
the worker's mailbox takes the same lane rule as the phone's actor
(F150, F151), I/O-class commands parked and every other command served
meanwhile.

# Goal

A person can open the web client in a browser, enrol, unlock, write and
format notes, tick checklists, label, search, trash and restore, see the
other device's edits land live, and install it as a desktop app; find in
page, native selection and a password manager work because it is a page.

# Acceptance Criteria

- The golden path (enrol, create, edit, format, label, delete to the
  trash, sync) runs in Chromium and Firefox against a stack of this
  branch, checked by a browser-driven script the way
  `mobile/tool/golden_path_check.py` checks the phone (`F117` ports it
  there from `frontend/tool/`).
- `backend/tool/smoke_test.py` checks this shell's web image over HTTP
  (served, the isolation headers, the API origin it is joined to):
  `F117` drops section 12, which checked the Flutter web image, and
  leaves the image's checks to the task that ships the next one.
- `core/bindings/wasm/check/check.mjs` takes the COOP/COEP headers it
  serves from this shell's image (its nginx config, or whatever serves
  the page) rather than from the two constants `F117` leaves in place of
  `frontend/nginx.conf`, so the worker check and the image cannot drift.
- The grid fills the width with Keep's column width; the surfaces picked
  in preparation are each checked against Keep on a desktop browser and
  named in the result.
- Ctrl+F finds note text, a password manager fills the enrolment form,
  the page's first load is measured and written down.
- The page installs as a PWA and opens offline.
- A `web/` component page under `doc/` describes the shell; the deployment
  page describes the image; ADR-0038 moves from `none` to `partial`.

# Evidence

- ADR-0038 r1, r4, r5, r6; ADR-0037 as superseded, for what a browser
  cannot hold
- F093's description, absorbed here and deprecated
- `F117`'s `30-plan.md` (2026-09-26): the golden path's port, section
  12's removal and `check.mjs`'s header constants
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 1 to 3

# Notes from other tasks

- 2026-10-18 (lead): since B045 and B056 the core has two synchronous
  pure functions in the Flutter binding, `removed_by_return` and
  `title_insertion` (`core/doc/architecture/bindings.md`, "A call is
  synchronous only because it is pure"). The browser shell cannot get
  them from the worker and must load them into the page.
