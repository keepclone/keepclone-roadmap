# Stop the cost of saving a keystroke growing with the note's history

# Abstract

Every keystroke saves the open note by writing the whole note out, and
that takes longer as the session goes on: from 58 to 230 µs over 1,600
keystrokes on a computer. A note whose old history has been trimmed is
worse, because the note library rebuilds the trimmed copy from scratch
on every save (39 to 268 µs). It was measured and left unfixed, and
whether it matters on a phone is not yet measured.

# Context

## The path, at 3835d23d

```yaml
core/crates/keepclone-sync/src/engine.rs:1210-1263 merge_edit:
  :1258 record.document = document.to_local()?   - every keystroke
core/crates/keepclone-document/src/loro/document.rs:
  781-784 export_local -> export_snapshot
  122-124 export_snapshot: doc.export(ExportMode::Snapshot)
loro-internal-1.16.0/src/encoding/fast_snapshot.rs:286-298
  encode_snapshot_inner: a document with a shallow root store takes
  export_shallow_snapshot_inner(doc, shallow_since_frontiers) on every
  call - "TODO: PERF: this can be optimized by reusing the bytes of gc
  store"
```

## What each path walks (read in loro-internal 1.16.0, not measured)

```yaml
full document (fresh):
  change_store.rs:211 encode_all -> :905 flush_and_compact re-encodes
  only the blocks not yet flushed (a block holds up to 4 KiB), then
  loro-kv-store mem_store.rs:235 export_all rebuilds the table over all
  blocks. Whether this keeps growing past one block, or levels off, is
  not known.
trimmed document (shallow):
  shallow_snapshot.rs:339 export_change_store_from -> change_store.rs
  :217 export_from re-inserts and re-encodes every change since the
  trimmed root ("PERF: ... needs to parse and re-encode the blocks").
  This grows with every change since the root, across sessions, until
  the next trim. The next trim cuts at ninety days, not closer
  (compact.rs, pass.rs HORIZON_MILLIS).
```

A note this device first received from the server is stored in the
trimmed form too: a checkpoint is a shallow snapshot
(`document.rs` `export_checkpoint`), and `apply.rs` `import` stores what
a blank document made of it. So on a second phone every note pays the
trimmed path. This is read from the code; the measurement confirms it.

## The figures (B109, `40-log.md`, "merge_edit's steps on Loro")

```yaml
host, µs                          N=0   N=1600  slope per keystroke
kept.export_local, fresh start     58     230     0.11
kept.export_local, shallow start   39     268     0.14
steady keystroke, N=1 (B117)     1,200-1,600
```

B109's arm took the kept copy as a reader decodes it; `merge_edit`
now holds it in the editing form (B118, `Kept::held_as`). Nothing has
been measured since that change, and nothing at a history longer than
one session.

## Where it was left

- `B109`'s result, Follow-up: "The store's snapshot export,
  0.11-0.16 us/ks: recorded, not fixed."
- `B118`'s plan, Boundaries: "a compacted note's per-keystroke shallow
  export (F3), the store's snapshot export residual (T053)".
  `T053` is about the bytes a character adds to the stored note, not
  about the time an export takes. `T053` keeps the bytes.
- `U017` asks whether a note is stored in a second form so that a
  reopen does not grow with history. A journal of keystrokes (below)
  is also a second stored form, so the two are one storage question.

## Shapes

- Decided: **measure first, on a phone, at histories up to 20,000
  changes held.** The number decides between accepting the term and
  changing the storage. The rule is in `30-plan.md`.
- Decided: **write the row less often** is rejected. It keeps typed
  text only in memory, which ADR-0016 forbids ("no edit stays only in
  memory"), and Google Keep keeps what was typed when the app is
  killed.
- Decided: **no patched or upgraded Loro** in this task; Loro stays at
  1.16.0, as B118 kept it.
- Held for the maintainer, only if the number says the term matters:
  **append the keystroke's delta and fold it into the row later** (a
  per-record journal; B109's first preparation called it V2). It
  changes what the device stores and needs migration 0011. See
  `30-plan.md`, "Held for the maintainer".

# Goal

A keystroke's write does not grow with the history the open note
holds, and a compacted note's write costs no more than a fresh note's.
Otherwise, the reason the term is accepted is written down with a phone
figure (the lead's V4 of 2026-10-10 makes the phone figure a
confirmation, not a gate: the host figure is an order of magnitude
under the written 50 ms bar).

# Acceptance Criteria

- The row export is measured in release on the host (and on an arm64
  phone as a confirmation, the lead's V4 of 2026-10-10), fresh and shallow, with the kept copy in the form `merge_edit`
  holds it, at 0, 1,600 and 20,000 changes held. The figures are in the
  log.
- Either `core/doc/architecture/storage.md` says why the term stands,
  with those figures, or the chosen shape brings both slopes to at most
  0.02 µs per keystroke on the host, with the row still decoding to the
  same document (a test).
- A change to what a row holds is argued against ADR-0040 and ADR-0016
  and is made only on the maintainer's word. If an ADR changes, it is
  revised.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in `B118`'s preparation (2026-09-25; `30-plan.md`, the
  rejected option (a) and Boundaries, F3), on figures from `B109`'s
  `40-log.md` (arm D, a shallow start) and `50-result.md`, Follow-up.
- `core/crates/keepclone-sync/src/engine.rs:1210-1263`
- `core/crates/keepclone-document/src/loro/document.rs:122-124,
  781-784`
- `loro-internal-1.16.0/src/encoding/fast_snapshot.rs:286-298`,
  `encoding/shallow_snapshot.rs:339`, `oplog/change_store.rs:211-249,
  905-943`
- The journal design: B109's first plan, store commit `47ad416`
  (`30-plan.md`, cause table, row H1).
- `T053`: bytes per character, which B118 named for this term
- `U017`: the reopen's linear cost, and a second stored form
