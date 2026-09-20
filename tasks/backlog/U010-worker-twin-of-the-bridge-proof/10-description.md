# Drive the same slice through a Web Worker, to prove the core's API is message-shaped

# Abstract

U008's slice through wasm in a Web Worker with a bare page: types
generated to TypeScript, events over `postMessage`, a fake `Http`; the
check that what the phone shell shapes first is something a message can
carry.

# Context

F099's spike, cut while F100 was split because it guards F100's output.
ADR-0038 r7 lets the first shell shape the facade and the second move
it. The application API F100 builds in the core is shared with the web
client in full, and the browser reaches the core only by messages to a
worker (r5), so an API built around handles, callbacks or a stream type
the bridge happens to offer would be built again. U008 works under the
rule that everything crossing is plain data; this task is the converse
check, and it is cheap once U008's slice exists.

The wasm binding collapses every error to a `JsError` string today and
`Account` is compiled out of `wasm32` because `reqwest` does not build
there. This task takes `Account` onto `wasm32` only as far as a fake
`Http` allows; the `fetch` adapter stays F099's.

No React, no router, no layout: a bare page, one worker, the list window
and the open note as text.

## Open questions

- Which generator writes the TypeScript types (`ts-rs`, `specta`,
  `tsify`), judged on whether a Rust rename breaks the TypeScript build.
- Whether `Account`'s futures and its runtime assumption survive a
  single-threaded worker.
- How an error keeps its kind across `postMessage`.

# Goal

F100's core tasks are reviewed knowing their API crosses a worker
boundary unchanged, or with the list of what has to move.

# Acceptance Criteria

- The slice runs in Firefox and Chromium: a window of cards, an opened
  note, an edit applied, a change event received by the page, all as
  messages.
- The message types are generated from the Rust types, and renaming a
  field in Rust fails the TypeScript build.
- The result lists every place U008's API shape did not survive, or says
  that it did; F099's description is updated from it.
- The code is a branch; nothing lands beyond what the result names as
  ready to keep.

# Evidence

- ADR-0038 r4, r5, r7
- `core/bindings/wasm/`, its check page and worker
- F099's "Left by F101 and F098"
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
