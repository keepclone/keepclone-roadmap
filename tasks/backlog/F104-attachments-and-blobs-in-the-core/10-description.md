# Give the core a note's pictures: sealed blobs, their transfer and the image port

# Abstract

ADR-0014 and ADR-0034 in the core: a blob table, sealing and the content
address, upload and download beside the pass, the note operations for
attachments, the copies' re-sealing, and the `Image` port a shell fills.

# Context

The core half of unit 10 of F100's map, shared with F099 in full, and
the part of the re-plumbing nobody had named: F100's description lists
"the pickers" as a port and says nothing of what is behind them. The
core has `AttachmentRef` on a note and `Session::add_attachment` and
`remove_attachment`, but no `NoteOperation` reaches them, the storage
crate has no blob table, the sync crate has no transfer, and ADR-0038's
`Image` port does not exist. The Dart client has all of it —
`sync/domain/blob_service.dart` (attach, open, upload, fetch, the
too-large and account-full outcomes, a copy's re-sealing) and 1,400
lines of attachment presentation — so a shell over the core would lose
pictures the Dart app has.

What is settled and only needs building: a blob is sealed on the device
and addressed by the hash of its ciphertext, one attachment belongs to
one note, 10 MiB a blob, `PUT`/`GET`/`DELETE /attachment/blobs/{hash}`
with their 410 and 404 answers, deletion explicit (ADR-0014); a note's
attachments are a list on its record (ADR-0034). What ADR-0040 changed
around it — a fork's copy, the horizon — has to be read against
ADR-0014 §4's table of which copy seals what again.

Rust only, and it does not wait for the spikes: bytes in, an address
out, and a transfer the engine runs. How a shell is told a picture
arrived is an event like any other and follows U008.

## Open questions

- Where the bytes live on each target: files beside the SQLite file
  natively, OPFS in the worker, or rows; encrypting the local store is
  F036's and not decided here.
- What the `Image` port is for: decoding and downscaling are pixels'
  work the platform does well, the size limit and the address are rules.
- How much of the Dart transfer policy carries over unchanged (uploads
  outside the record flush, downloads only for blobs a note names,
  retry of a too-large upload) and whether F087's Wi-Fi rule is shaped
  in now.

# Goal

A shell attaches a picture to a note with one command and draws it from
bytes the core hands back, on this device and on the next one, holding
no key and speaking no HTTP.

# Acceptance Criteria

- Through the facade a test attaches bytes to an open note, syncs, and a
  second account's device opens the same bytes; a blob over the cap, a
  full account, a deleted blob and an address mismatch are each a typed
  outcome.
- Removing an attachment and deleting a note delete their blobs on the
  server as ADR-0014 §5 says; a fork's copy seals again exactly what §4's
  table names.
- `Image` is a trait with a hand-written fake.
- Live tests cover the transfer against a backend of this branch;
  `cargo clippy` is clean on both targets.
- `core/doc/architecture/` gains the page for it, the storage page names
  the table, and the slice registry matches.

# Evidence

- ADR-0014; ADR-0034; ADR-0040; ADR-0038 (the ports)
- `doc/architecture/wire-contract.md`, Attachments
- `frontend/lib/sync/domain/blob_service.dart`,
  `frontend/lib/notes/presentation/attachments/`, the reference being
  replaced
- `core/crates/keepclone-document/src/session.rs`, `add_attachment`
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
