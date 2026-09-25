# Ask whether the document is blank before decoding a row's change store to find its cut

# Abstract

Before a document imports bytes, `horizon::reaches_cut` checks that the
document holds the history a checkpoint's cut stands on. To do that it
first asks Loro for the blob's metadata. For a snapshot, Loro builds
that by decoding the whole change store into a throwaway document. Only
then does `reaches_cut` check whether the importing document is blank,
the one case where the metadata is not needed. Every decode of a stored
row imports into a blank document. So every decode reads the change
store twice.

# Context

## The order, at 26eabe0

```yaml
core/crates/keepclone-document/src/loro/horizon.rs:70-80 reaches_cut:
  LoroDoc::decode_import_blob_meta(bytes, true)   # first
  if mode != ShallowSnapshot || doc.oplog_vv().is_empty()
      return Some(true)                            # then
core/crates/keepclone-document/src/loro/document.rs:
  156-161 opened_over: blank(peer), then import(row)
  612-618 from_local -> from_checkpoint -> opened_over
  620-637 import: reaches_cut, then LoroDoc::import
loro-internal-1.16.0/src/encoding.rs:553-566 decode_import_blob_meta
loro-internal-1.16.0/src/encoding/fast_snapshot.rs:541-568
  decode_snapshot_blob_meta: LoroDoc::new(), then
  oplog.decode_change_store(the whole oplog bytes), then reads the
  frontiers and timestamps off it
```

A blank document answers `Some(true)` whatever the metadata says. A
blank document is exactly what `from_local` imports into. Every note
row decode is a `from_local`: a reopen, `Account::note`, a seal, a
pull, a fork, a compaction, a blob walk, and after `T027` every index
miss.

## What it is worth

This has not been measured. Loro imports the change store lazily
(`B118`'s plan: `import_all` leaves the blocks encoded), and the
metadata path may be just as lazy. In that case the throwaway decode
is a small part of a `from_local`. The first step is to measure how
large that part is. If it is small, the reorder is still correct but
may not be worth a change of its own.

## Relation to T027 and B118

- **`T027`** removes the closed-note decodes from a steady keystroke
  and from a tick, through a device-local index. It changes how many
  `from_local` calls run, not what each one costs. Reopens, single-note
  reads, seals, pulls and index misses still decode twice. So `T027`
  does not remove this, and this is placed before `F117` next to it.
- **`B118`** keeps `horizon.rs` untouched as a boundary and changes
  how a session is opened (`for_editing`). It lands first. This task
  is re-read against the import path `B118` leaves.

## Answered in preparation

- **`LoroDoc::import` repeats every check the metadata makes.** It
  parses the header with the checksum (`loro.rs:614`), decodes the same
  change store with the same per-block checksums or the same updates,
  and refuses the same outdated modes; a failed snapshot import resets
  a blank document to empty (`fast_snapshot.rs:250-254`). So a
  malformed row still comes out as `MalformedBytes` from `import`, and
  the document stays blank. What changes is `reaches_cut`'s own answer
  for a blank document and unreadable bytes: `None` today, `Some(true)`
  after. That `None` is the throwaway decode, so no reorder that skips
  the decode keeps it.
- **Loro exposes the mode and start frontiers only through
  `decode_import_blob_meta`** (`loro/src/lib.rs:202`). For updates it
  parses every change (`fast_snapshot.rs:569-612`), not lazily.
- **A delta into a document that is not blank keeps its metadata
  read.** Checking the mode first would mean reading Loro's header by
  hand. It is a finding (the plan's Findings), not this task: it
  matters for B118's second import of a compacted row, not for a
  keystroke's delta.
- **`MapRecord` has the same order** (`map_record.rs:266-274`,
  `cuts_where_this_record_starts`), and gets the same reorder.
- **B118's `for_editing` imports a full row's updates into a blank
  document**, so it pays the doubled parse of every change today, and
  the reorder removes that too.

# Goal

Decoding a stored row reads its change store once. A document that is
not blank is still refused a checkpoint whose cut it does not reach.

# Acceptance Criteria

- `from_local` of the 200-line note and B118's reopen are measured in
  release before the change, fresh and compacted, from 0 to 1,600
  keystrokes, and again after it. Both runs are in the log.
- `reaches_cut` and `cuts_where_this_record_starts` answer a blank
  document without reading the blob, pinned by a test that is red if
  the metadata is read first.
- `Document::import`, `from_local` and `from_checkpoint` answer the same
  in every row of the plan's case table: blank, compacted, full
  history, a root exactly at the cut, behind the cut, and unreadable
  bytes. A document that is not blank still gets `BehindCut` for a
  shallow snapshot whose start it does not hold. A malformed row still
  gives `DocumentError::MalformedBytes` and leaves a blank document
  blank.
- No message change; the core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in `B118`'s preparation (2026-09-25; `30-plan.md`, "What a
  reopen builds", and Boundaries: "the meta decode in `reaches_cut`
  (F2)").
- `core/crates/keepclone-document/src/loro/horizon.rs:65-80`
- `core/crates/keepclone-document/src/loro/document.rs:156-161,
  612-637`
- `loro-internal-1.16.0` `src/encoding.rs:553-566`,
  `src/encoding/fast_snapshot.rs:541-568`
- `T027`, `B118`: the neighbours
