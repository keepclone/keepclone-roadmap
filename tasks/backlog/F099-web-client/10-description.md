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

# Goal

A person can open the web client in a browser, enrol, unlock, write and
format notes, tick checklists, label, search, trash and restore, see the
other device's edits land live, and install it as a desktop app; find in
page, native selection and a password manager work because it is a page.

# Acceptance Criteria

- The golden path (enrol, create, edit, format, label, delete to the
  trash, sync) runs in Chromium and Firefox against a stack of this
  branch, checked by a browser-driven script the way
  `frontend/tool/golden_path_check.py` checks the phone.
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
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 1 to 3
