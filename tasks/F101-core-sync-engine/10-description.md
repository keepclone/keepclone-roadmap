# Sync every record as encrypted deltas and checkpoints from the core

# Abstract

The core gains the sync engine and the server its wire for it: every
record's rows are padded, encrypted deltas and checkpoints, pulled as the
newest checkpoint and its tail, compacted behind a covered position, with
no compare-and-swap; proven live with the settings record.

# Context

ADR-0038 rebuilds the client as one Rust core. F096 gave the core crypto
and storage, F097 the note document with its sync surface (`version`,
`export_delta`, `export_checkpoint`, `from_checkpoint`, `import`). The core
has no sync at all today: no HTTP, no record envelope around `seal`/`open`,
no outbox, cursor or quarantine, and the facade does not reach the
document crate. The backend has the blind log, pull, push, both purges and
the per-record compare-and-swap claim; it has no `kind` and no compaction.
The Dart sync engine (`frontend/lib/sync/`) is the behavioural
specification (ADR-0038 r7): the outbox, the five-second cadence and the
commit on close, cursor pull before push, the gate (ADR-0028), quarantine
(ADR-0024), the format rungs (ADR-0026) and echo suppression.

**Every record is a CRDT document** — the maintainer's decision,
2026-09-17: "if we switch to CRDT we should do it fully". Labels, settings
and device names are hand-merged per entry by the Dart client today
(`doc/architecture/account-records.md`); a Loro map gives that merge, so
porting the hand-written merges would build a second sync path. One wire
shape, one engine, one set of tests. This contradicts ADR-0040 r8 and
ADR-0018 (labels, settings and devices "stay plain records with
last-writer-wins"); the change is intended and this task revises both. No
whole-record row and no compare-and-swap is left anywhere.

This task was cut out of F098 on 2026-09-17: the engine and the wire here,
the record types over it (labels, devices, the settings entries' meaning,
notes, the horizon and its fork) in F098. The settings record is the first
real type, because a live test needs one and it is the smallest.

**Decisions taken in preparation.** *Maintainer* (2026-09-17, through the
orchestrator): every record is a document, as above; nothing has shipped,
so the Dart client may stop syncing until F100, `V1__init.sql` is edited
in place, and neither the envelope's `v`, the payload format generation
nor the API version moves; two tasks, phased plans, no parallel
implementations. *Orchestrator* (on the maintainer's latitude): `kind`
(`checkpoint` or `delta`) is a plaintext push and pull field beside
`record_id`, not inside the envelope; pull and `records:fetch` answer with
the newest checkpoint and its tail; the server keeps three checkpoints per
record, a server setting; **a checkpoint push carries, in plaintext, the
log position its writer had pulled through, and a row is dropped only when
a retained later checkpoint covers it**, because a delta pushed between a
writer's pull and its checkpoint sits behind the checkpoint in log order
without being in it; every sealed record is padded to a 512-byte floor and
Padmé above it, which answers the design note's open question and rewords
ADR-0041 from note payloads to every record payload; `reqwest` is the
native HTTP adapter; live tests run from Rust against a backend of the
executor's own, never the shared `:8080` stack; `frontend/test_live/` is
deleted, since the Dart wire test cannot pass against this wire and the
Dart sync goes in F100. *Preparation* (open to veto): the field is named
`pulled_through_seq`; compaction runs inside the push that stores the
checkpoint; the sealed plaintext carries a small header (`type`, `format`,
`min_read`, `min_write`) before the document bytes, inside the padding,
and `type` names what a record is so that `kind` keeps ADR-0040's
meaning; the exit flush pushes only after this process completed a pull;
a record with a held or pending row writes no checkpoint; the engine is a
new crate, `keepclone-sync`; the checkpoint *policy* is a seam here (a
record's first push is a checkpoint, nothing else asks for one) and the
tail-size rule is F098's.

# Goal

Two devices with the core, a keyring and a token each, edit the settings
record offline and converge when they come back, through a server that
stores padded ciphertext, a `kind` and a covered position and nothing
else; a fresh device reads the same record from the newest checkpoint and
its tail; a record that cannot be applied is held, not skipped, and a
server that refuses, is unreachable or is full never costs an edit.

# Acceptance Criteria

- The server stores `kind` and, on a checkpoint, `pulled_through_seq`
  beside `record_id`; a push missing either where required, carrying a
  position on a delta, or naming a position above the account's last
  sequence, is refused for that record only, with a stable reason code.
- Pull and `records:fetch` omit a row that a later checkpoint of the same
  record covers; a fresh device's pull of a record with three checkpoints
  and a tail returns the newest checkpoint and the tail.
- After a checkpoint push, the log holds the three newest checkpoints per
  record plus any older one no retained checkpoint covers, and no row a
  retained checkpoint does not cover is gone; a named backend test shows a
  delta pushed between a writer's pull and its checkpoint survives
  compaction and reaches a fresh device.
- `expected_seq_by_record_id` and `record_version_moved` are gone from
  the server, its tests, `smoke_test.py` and the docs.
- A conformance vector under the crypto crate pins the 512-byte floor and
  the Padmé lengths; two records whose sealed bodies are both under the
  floor seal to ciphertexts of one length.
- Through the facade, against a backend brought up as `backend/README.md`
  describes: two devices converge on concurrent settings edits (different
  keys: both; the same key: one value on both); a replayed push stores
  nothing new and retires its row; a third, fresh device reads the same
  settings; a record deleted on one is gone on the other.
- Against the fake server: an edit is queued after the cadence's quiet
  and at once on close; a killed process resumes owing it; an unreadable
  row is held, freezes its record both ways and applies on a later pass
  once readable; a refused record is held and costs no other record; an
  unreachable server and a 5xx leave rows queued; a 426 stops sync; a full
  account pauses what adds bytes and resumes when storage says there is
  room.
- `doc/architecture/wire-contract.md`, `history.md`, `sync-loop.md`,
  `doc/encryption.md`, `doc/security.md`, `backend/CLAUDE.md` and a new
  `core/doc/architecture/sync.md` describe what was built; ADR-0012,
  ADR-0016, ADR-0018, ADR-0024, ADR-0026, ADR-0027, ADR-0028, ADR-0040 and
  ADR-0041 carry the revision; `cairn adr check` is clean.

# Evidence

- ADR-0040, ADR-0041, ADR-0038 r7; ADR-0012, ADR-0016, ADR-0018,
  ADR-0021, ADR-0024, ADR-0026, ADR-0027, ADR-0028 as they stand
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, fork 5 and
  `still_open` (padding of labels and settings)
- `core/doc/architecture/document.md`, "The sync surface" and its trap
- `doc/architecture/account-records.md`: the per-entry merges a map
  replaces
- F098 before its 2026-09-17 re-scope, in the store's history
