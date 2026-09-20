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

U008 ended in a proposed application API — commands in, one `CoreEvent`
enum out carrying an `origin`, projections answered in windows,
`close_view`, ids and never a handle — and in the claim that a worker
should be able to reuse those shapes unchanged, the reason for any that
cannot being "a finding worth a note of its own". This task is that
note.

The wasm binding collapses every error to a `JsError` string today and
`Account` is compiled out of `wasm32`. F103 since made the account's
lifecycle — `Enrolment`, the `SecureStore` port, the API client —
compile for `wasm32-unknown-unknown` over its ports, and made
`keepclone-sync` an unconditional dependency of the facade, so Loro is
in the browser build and nothing has measured what it costs. This task
takes `Account` onto `wasm32` only as far as a fake `Http` allows, says
exactly what is left holding it back, and measures the bundle. The
`fetch` adapter stays F099's and is not written here.

No React, no router, no layout: a bare page, one worker, the list window
and the open note as text.

## Settled in preparation, 2026-09-20

The maintainer was away; each of these is the sensible default, recorded
in `30-plan.md` as open to veto. Confirming them is what raises this
task's `ai_confidence` to 5.

- **`tsify-next` writes the TypeScript**, because the types then land in
  `wasm-pack`'s own `.d.ts` on every ordinary build, with no second
  generator whose output can go stale. `ts-rs` is the named fallback.
- **The worker is the actor.** No thread and no tokio: the state is a
  `thread_local` inside the module and futures run on the worker's event
  loop through `wasm-bindgen-futures`.
- **An error keeps its kind by being a variant**, not a message: the
  reply is a tagged union like the event, so a failure narrows in
  TypeScript the way a `NoteChanged` does.
- **The branch is cut from U008's**, so the spike's message types are
  reused by copying one file, and the answer to "did they cross
  unchanged" is a `diff`.
- **The facade may be patched on the throwaway branch** to get `Account`
  onto `wasm32`; that patch is evidence for the write-up and never
  lands.
- **The deliverable is a design note of its own**, not a section added
  to U008's.
- **Persistence is OPFS for one device and memory for the second**,
  falling back to memory for both, with whichever was used stated.

# Goal

F100's core tasks are reviewed knowing their API crosses a worker
boundary unchanged, or with the list of what has to move; and F099 knows
what its `fetch` adapter has to satisfy and what the browser pays for
the core in bytes.

# Acceptance Criteria

- The slice runs headless in Firefox and Chromium: a window of cards, an
  opened note, an edit typed into it, and a second account's edit landing
  in that open note without a reopen — every step a message across
  `postMessage`, driven by one runner that exits non-zero unless every
  step passed.
- The TypeScript vocabulary is generated from the Rust types by the
  build, with no hand-written mirror: the page reads `event.viewId` and
  never `event["viewId"]`, narrows the event sum type on its tag, and
  renaming a field in Rust makes the TypeScript check fail naming the
  page's call sites. The rename is run once and its output quoted.
- The write-up lists, message by message, where U008's proposed API
  crossed unchanged and where it had to change shape, with the reason for
  each; the diff between the two message files is the evidence.
- It says what replaced U008's actor thread and its tokio runtime, and
  whether the engine's futures ran on the worker's event loop unchanged.
- It states what keeps `Account` native-only after F103, as the minimal
  patch that makes `keepclone-core` build for `wasm32-unknown-unknown`
  with `Account` in it, file by file — or, where that patch does not
  close, the list of what the build kept naming; how far the fake `Http`
  carried the slice; and what F099's `fetch` adapter must satisfy. No
  `fetch` adapter is written.
- Measured and written down: the wasm module raw, after `wasm-opt`,
  gzipped and brotli'd, with what Loro costs it isolated or the reason it
  could not be; and the page↔worker round trip for one keystroke beside
  an empty message, median of at least five, comparable with U008's
  table.
- The write-up is one design note, indexed; the returning commit carries
  that note, its index row and any trap on the page whose subject it is,
  and nothing else. The code is a branch; nothing else lands.
- F099's amendment is written out as exact text in `50-result.md`, for
  the maintainer to apply.

# Evidence

- ADR-0038 r4, r5, r6, r7
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`,
  fork 2
- U008's write-up, `doc/design-notes/2026-09-20-working-over-the-bridge.md`
  — the proposed application API, and "what it costs the browser"
- F103's result: the lifecycle compiles for `wasm32`, `keepclone-sync` is
  unconditional, nothing measured the bundle
- `core/bindings/wasm/`, its `check/` page, worker and runner
- `core/doc/architecture/storage.md` — the OPFS VFS exists only in a
  worker
- F099's "Left by F101 and F098"
