# Stop writing the whole document on every editor operation

# Abstract

Every editor operation commits its own durable transaction and rewrites
the whole document into it, so one keystroke costs 14 ms on a real file
system natively and 10-30 ms in a browser, and part of that cost grows
with the length of the note.

# Context

Two separate costs sit on one keystroke, and preparation measured both at
`3e81883` (the numbers, the build and how to re-run them are in
`30-plan.md`).

**One durable commit per keystroke, flat.** `edit_note` writes through
`SyncEngine::write_note`, one `Storage::transaction` per operation. On
the settings SQLite is actually running — `journal_mode = delete`,
`synchronous = FULL`, neither chosen here, both compiled-in defaults —
that commit costs 9.5 ms whether it carries 40 bytes or the whole note.
It is the dominant term, it does not care how big the note is, and
nothing that makes the write *smaller* moves it. `journal_mode = WAL`
with `synchronous = NORMAL` takes the same commit to 16 µs.

**One full decode and re-encode of the note per keystroke, growing.**
`merge_edit` rebuilds the stored document from its bytes to merge one
character in, then encodes it again: 152 µs on a 200-byte note and
961 µs on a 100 KB one. This is what the task was originally filed about.

**The 0.33 ms native figure previously recorded is an in-memory
database.** Re-measured: `:memory:` costs 0.40 ms and the identical code
on a file costs 14.3 ms. So the phone is not spending 4.7 % of a frame
per keystroke — it has the same problem the browser has, and U010's
"thirty to ninety times worse in wasm" is comparing a file system against
memory rather than wasm against native.

This blocks `F099`: a web shell that sends one command per keystroke
drops frames. It is not only F099's, and the phone is not exempt.

`F108` is done, so a pass now seals the note an editor holds open; any
fix here has to leave that true, and `application-api.md` forbids a
debounce, a second schedule and a "seal only deltas while open" rule by
name.

# Goal

An editor operation costs about the same on a long note as on a short
one, and a keystroke on a real device — phone or browser — is inside a
frame.

# Acceptance Criteria

- A keystroke no longer waits on a durable commit of its own at the
  settings the core ships, and the browser reading is re-taken and
  written down: a committed write on OPFS is inside 16.7 ms.
- A keystroke's cost no longer grows with the length of the note, pinned
  by a test that edits a long note and a short one and compares.
- A database that will not take the journal mode the core asks for is an
  error naming what it got, not a database quietly running on the old
  one.
- What the core now promises about a kill is written down where the next
  reader looks for it (`core/doc/architecture/storage.md`).
- `cargo test` and the live tests stay green; undo, anchors and fork
  detection are unchanged.
- Nothing is added to `application/messages.rs`: no new message crosses
  `F110`'s bridge.

# Open questions

- **How much of what somebody typed may a crash take?** Every fix trades
  durability differently, and the options, their measured costs and a
  recommendation are the first section of `30-plan.md`, written for the
  maintainer to answer. Until it is answered this task is not ready.

# Evidence

- `30-plan.md`, "Analysis" — the measurement at `3e81883`, the library
  defaults read from the pinned sources, and the bench that produced them
- `doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md`, "The
  numbers" and "The wasm build is the story"
- `doc/design-notes/2026-09-20-working-over-the-bridge.md`, "Reading the
  keystroke number"
- `U010`'s `50-result.md`, follow-up 2
- ADR-0016, revision of 2026-08-07 — "no edit stays only in memory"
