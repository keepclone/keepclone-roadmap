# Stop a keystroke re-exporting the open note's whole snapshot, and a compacted note re-deriving its shallow one

# Abstract

On every keystroke the open note's row is rewritten as a whole Loro
snapshot, exported from the engine's kept copy. The export grows with
the session: B109 measured 58 to 230 µs over 1,600 keystrokes on the
host. A note that compaction has cut is worse, because on each export
Loro rebuilds the shallow snapshot from scratch instead of reusing the
bytes it already has; Loro's own source marks this "TODO: PERF". B109
recorded the term and left it. No task holds it.

# Context

## The path, at 26eabe0

```yaml
core/crates/keepclone-sync/src/engine.rs:1166-1169 merge_edit:
  record.document = document.to_local()?  - every keystroke
core/crates/keepclone-document/src/loro/document.rs:
  606-609 export_local -> export_snapshot
  119-121 export_snapshot: doc.export(ExportMode::Snapshot)
loro-internal-1.16.0/src/encoding/fast_snapshot.rs:286-298
  encode_snapshot_inner: a document with a shallow root store takes
  export_shallow_snapshot_inner(doc, shallow_since_frontiers) on every
  call - "TODO: PERF: this can be optimized by reusing the bytes of gc
  store"
```

## The figures (B109, `40-log.md`, "merge_edit's steps on Loro")

```yaml
host, µs                          N=0   N=1600  slope per keystroke
kept.export_local, fresh start     58     230     0.11
kept.export_local, shallow start   39     268     0.14
steady keystroke, N=1 (B117)     1,200-1,600
```

At 1,600 keystrokes the export is about a sixth of a steady keystroke.
It is the largest term that still grows after `B109` and `B118`. It is
smaller than the row decode that `B118` addresses and the closed-note
decodes that `T027` addresses. Both starting points grow; the shallow
one grows a little faster and ends higher.

## Where it was left

- `B109`'s result, Follow-up: "The store's snapshot export,
  0.11-0.16 us/ks: recorded, not fixed."
- `B118`'s plan, Boundaries: "a compacted note's per-keystroke shallow
  export (F3), the store's snapshot export residual (T053)".
  `T053` is about the bytes a character adds to the stored note, not
  about the time an export takes. It has no criterion that would
  cover this term, so the term is filed here. `T053` keeps the bytes.

## Candidate shapes, none examined

- **Write less than a snapshot per keystroke.** For example, append
  the keystroke's delta and fold it into a snapshot at the seal. This
  changes what a stored row is. ADR-0040 and the seal's rules
  (`seal.rs`) decide whether that is allowed.
- **Reuse the shallow store's bytes.** This is Loro's TODO. It means
  either a change upstream or a way around it on our side. B118 rules
  out a patched Loro for itself, not for this task.
- **Accept it.** A phone figure decides this.

# Goal

A keystroke's write does not grow with the history the open note
holds, and a compacted note's write costs no more than a fresh
note's. Otherwise, the reason the term is accepted is written down with
a phone figure.

# Acceptance Criteria

- The export is measured on a phone, fresh and shallow, at 0 and 1,600
  keystrokes, and the figures are in the log.
- Either the chosen shape brings both slopes to at most 0.02 µs per
  keystroke on the host, with the row still decoding to the same
  document (a test), or the page that covers a keystroke's cost
  (`core/doc/architecture/storage.md`) says why the term stands.
- A change to what a row holds is argued against ADR-0040 before it is
  made. If the ADR changes, it is revised.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in `B118`'s preparation (2026-09-25; `30-plan.md`, the
  rejected option (a) and Boundaries, F3), on figures from `B109`'s
  `40-log.md` (arm D, a shallow start) and `50-result.md`, Follow-up.
- `core/crates/keepclone-sync/src/engine.rs:1166-1169`
- `core/crates/keepclone-document/src/loro/document.rs:119-121,
  606-609`
- `loro-internal-1.16.0/src/encoding/fast_snapshot.rs:286-298`
- `T053`: bytes per character, which B118 named for this term
