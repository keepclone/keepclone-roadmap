# Stop writing the whole document on every editor operation

# Abstract

`edit_note` writes the whole document to storage on every operation, so a
keystroke costs 0.33 ms natively and 10-30 ms in a browser, and the cost
grows with the length of the note.

# Context

Found by `U008` while pricing a keystroke over the bridge: of 787 µs per
operation in a release build, 348 µs is the core's own document write
(`core/crates/keepclone-core/src/account/notes.rs`). It is also a
measurement trap — three readings taken against one note reported the
last as twice the slowest, because the note had grown.

`U010` reproduced it in the browser, where the same code on an OPFS
synchronous access handle costs **10-30 ms per keystroke against 0.33 ms
native, a factor of thirty to ninety**, and closing every view barely
moves the number. So it is the write, not the projection.

This is on `F099`'s path: a web shell that sends one command per
keystroke drops frames, and no work on the boundary changes it. On the
phone it is 4.7 % of a 60 Hz frame and nobody will see it.

## Open questions

- Whether the fix is a delta write, a debounce, or a write-behind, and
  whether it lives in `keepclone-document`, in the facade's session, or
  in `keepclone-storage`.
- Whether it interacts with how `F108` decides to seal an open session.
  Both change the same write path, so this is best sequenced after
  `F108` even though it does not depend on it.

# Goal

An editor operation on a long note costs about what an operation on a
short one costs, and a browser keystroke is inside a frame.

# Acceptance Criteria

- A keystroke's cost no longer grows with the length of the note, pinned
  by a test that edits a long note and a short one and compares.
- The browser reading is re-measured and written down; a keystroke in a
  release wasm build is inside a 16.7 ms frame.
- `cargo test` and the live tests stay green; undo, anchors and fork
  detection are unchanged.

# Evidence

- `doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md`, "The
  numbers" and "The wasm build is the story"
- `doc/design-notes/2026-09-20-working-over-the-bridge.md`, "Reading the
  keystroke number"
- `U010`'s `50-result.md`, follow-up 2
