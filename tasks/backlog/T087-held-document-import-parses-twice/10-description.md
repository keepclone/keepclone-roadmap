# Stop an import of updates into a document that holds history parsing every change twice

# Abstract

Before it imports anything, the document asks whether the bytes reach
the cut it holds. To answer, it has Loro read the blob's metadata. For
a blob of updates, that read parses every change into a throwaway
document, and the import that follows parses them all again. `T084`
removes the read where the importing document is blank. Where the
document already holds history, the double parse stays: once per
reopen of a compacted note, once per keystroke on a tiny blob, and
once per delta a pull merges into a held note.

# Context

## The path, at 4c15ab2

```yaml
core/crates/keepclone-document/src/loro/document.rs:620-637 import:
  horizon::reaches_cut(&self.doc, bytes) first, then self.doc.import
core/crates/keepclone-document/src/loro/horizon.rs:70-79 reaches_cut:
  LoroDoc::decode_import_blob_meta(bytes, true) -> the mode; a mode
  other than ShallowSnapshot, or a blank document, answers Some(true)
loro-internal 1.16.0 encoding.rs:553-566 decode_import_blob_meta:
  FastUpdates -> :569-612 decode_updates_blob_meta: decode_updates of
  every change into a throwaway oplog - a full parse, not lazy
loro/src/lib.rs:202: the only public way to the mode or the start
  frontiers; nothing public reads the header alone
```

T084's preparation (its `30-plan.md`, "Where the second decode is
paid" and "Findings to file") lists the non-blank rows:

```yaml
B118 for_editing, compacted row, second import:
  the updates since the root into a document that already holds the
  root's state - every change since the root parsed twice, once per
  reopen of a compacted note (B118's branch f92ec12, not yet on main)
a keystroke's delta into the kept copy:
  core/crates/keepclone-sync/src/engine.rs:1158 - a tiny updates blob
```

Two more importers into a held document, read at 4c15ab2 and not in
T084's table:

```yaml
core/crates/keepclone-sync/src/apply.rs:307:
  a pull's delta merged into the stored note
core/crates/keepclone-core/src/account/notes.rs:488:
  an arrived edit imported into the open session
```

## Where it was left

`T084`'s plan rejects the ways around this for its own scope:
reading the header bytes by hand (a format nobody here owns),
`decode_import_blob_meta(bytes, false)` (it skips only the envelope
checksum), a trusted `import` for bytes this document exported
(a second entry point, "B118's and T085's territory"), and patching
Loro. `T085` is about the export side: a keystroke's snapshot and a
compacted note's shallow export. It is not about imports, so this is
filed on its own.

## Candidate shapes, none examined

- **A trusted import for bytes this process exported.** `for_editing`
  and the kept copy import what they have just exported themselves,
  and neither can be a shallow snapshot. Skip `reaches_cut` for those
  callers only.
- **Ask the cut question only of a shallow snapshot**, found some other
  way than a full metadata read. Loro offers none today.
- **Accept it**, with a figure that shows the share is small.

# Goal

An import of updates into a document that holds history parses those
updates once, or the reason the second parse stands is written down
with a figure.

# Acceptance Criteria

- After `T084`, the second parse is measured on the host in release:
  B118's compacted reopen at N = 400 and 1,600, a steady keystroke's
  delta import, and a pull merging one delta into a held note. The
  figures are in the log.
- Either the chosen shape removes the throwaway parse on the paths it
  covers, while `Document::import` answers the same in every case of
  T084's table (a test per row it touches), or `core/doc/architecture/
  document.md` says why the term stands.
- No Loro patch.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in `T084`'s preparation (2026-09-25; `30-plan.md`, "Where the
  second decode is paid", "What Loro does with the metadata", and
  "Findings to file": "A non-blank import of updates parses them
  twice").
- `core/crates/keepclone-document/src/loro/horizon.rs:70-79`,
  `core/crates/keepclone-document/src/loro/document.rs:620-637`
- `core/crates/keepclone-sync/src/engine.rs:1158`,
  `core/crates/keepclone-sync/src/apply.rs:307`,
  `core/crates/keepclone-core/src/account/notes.rs:488`
- `loro-internal-1.16.0/src/encoding.rs:553-612`
- `T085` covers the export side; `U017` covers the reopen's linear cost.
