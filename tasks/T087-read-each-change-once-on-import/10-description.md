# Stop the core reading each change twice when adding it to a note

# Abstract

Before adding changes to a note it already holds, the core checks
whether they reach past the note's trimmed history, and the note library
can only answer by reading every change in full; the import then reads
them all again. This happens once per reopen of a trimmed note, on every
keystroke (a tiny one), and for each change a sync merges into a stored
note. How much time it costs is not yet measured.

# Context

## The path, at 40764c99 (after T084)

```yaml
core/crates/keepclone-document/src/loro/document.rs:794-810 import:
  horizon::reaches_cut(&self.doc, bytes) first, then self.doc.import
core/crates/keepclone-document/src/loro/horizon.rs:77-86 reaches_cut:
  a blank document answers Some(true) without reading (T084); else
  LoroDoc::decode_import_blob_meta(bytes, true) -> the mode; a mode
  other than ShallowSnapshot answers Some(true)
loro-internal 1.16.0 encoding.rs:553-566 decode_import_blob_meta:
  FastUpdates -> :569-612 decode_updates_blob_meta: decode_updates of
  every change into a throwaway oplog - a full parse, not lazy
loro/src/lib.rs:202: the only public way to the mode or the start
  frontiers; nothing public reads the header alone
```

The imports into a document that holds history, at 40764c99. The
first three import updates this process has just exported; only the
pull imports bytes from outside it:

```yaml
for_editing, compacted row, second import:
  core/crates/keepclone-document/src/loro/document.rs:184-193 - the
  updates since the root into a document holding the root's state:
  every change since the root parsed twice, once per reopen
a keystroke's delta into the kept copy:
  core/crates/keepclone-sync/src/engine.rs:1242-1243 (merge_edit) -
  a tiny updates blob
an arrived edit into the open session:
  core/crates/keepclone-core/src/account/notes.rs:547-548
  (refresh_open_note) - the stored note's updates since the session
a pull's row merged into the stored note:
  core/crates/keepclone-sync/src/apply.rs:506 - a delta or a
  checkpoint from the server; the cut check is needed here
```

T084 timed the metadata read of a 200-line note's full updates at
29-92 µs over 0-1,600 keystrokes, a quarter to a half of their import
(`core/doc/architecture/document.md`, "Loro's blob metadata is a decode
of the blob"). The non-blank paths above are not yet measured.

## Where it was left

`T084`'s plan rejects the ways around this for its own scope:
reading the header bytes by hand (a format nobody here owns),
`decode_import_blob_meta(bytes, false)` (it skips only the envelope
checksum), a trusted `import` for bytes this document exported
(a second entry point, "B118's and T085's territory"), and patching
Loro. `T085` is about the export side: a keystroke's snapshot and a
compacted note's shallow export. It is not about imports, so this is
filed on its own.

## Shapes, as prepared

- **Merge a document's changes without the cut check.** A document
  handed another document, not bytes, exports the updates it lacks and
  imports them without reading their metadata: an updates export is
  never a shallow snapshot, so the check could only answer yes. It
  covers the first three paths above, never the pull.
- **Read the mode from Loro's header by hand**, which would cover the
  pull too. Rejected in preparation: a format this project does not
  own (`30-plan.md`, V3).
- **Accept it**, with a figure that shows the share is small.

Decided under a lead, open to veto (`30-plan.md`): the measurement
picks, per path, between the first shape and accepting, by a share
the plan fixes.

# Goal

An import of updates this process exported, into a document that
holds history, parses those updates once; or the reason the second
parse stands is written down with a figure. Bytes from outside the
process keep the cut check.

# Acceptance Criteria

- After `T084`, the second parse is measured on the host in release:
  the compacted reopen at N = 400 and 1,600, a steady keystroke's
  delta import, an arrived edit into the open session, and a pull
  merging one delta into a held note. The figures are in the log.
- On each path, either the chosen shape removes the throwaway parse,
  with the result the same as `Document::import` of the same bytes in
  every case of T084's table the path can reach (a test per case), or
  `core/doc/architecture/document.md` says why the term stands on that
  path, with its figure.
- Every byte this process did not export itself (a pulled row, a
  stored row) still goes through `Document::import` and its cut check.
- No Loro patch, no message or binding change.
- The core gate in `core/CLAUDE.md` is clean, and the sync crate's
  model gate in `doc/toolbox.md` prints nothing.

# Evidence

- Found in `T084`'s preparation (2026-09-25; `30-plan.md`, "Where the
  second decode is paid", "What Loro does with the metadata", and
  "Findings to file": "A non-blank import of updates parses them
  twice").
- `core/crates/keepclone-document/src/loro/horizon.rs:77-86`,
  `core/crates/keepclone-document/src/loro/document.rs:184-193,
  794-810` (at 40764c99)
- `core/crates/keepclone-sync/src/engine.rs:1242-1243`,
  `core/crates/keepclone-sync/src/apply.rs:506`,
  `core/crates/keepclone-core/src/account/notes.rs:547-548`
- `loro-internal-1.16.0/src/encoding.rs:553-612`
- `T085` covers the export side; `U017` covers the reopen's linear cost.
