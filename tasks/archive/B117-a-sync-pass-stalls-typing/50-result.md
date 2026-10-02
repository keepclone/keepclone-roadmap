# Result — B117

## Commit

```text
fix(sync): stop a sync tick stalling the note being typed in

While a note was open, the sync pass and the transfer pass every five
seconds decoded its grown row eight times between them and every other
note seven times, whatever moved: 50 -> 72 ms of stall a tick at 20
notes over a session, against a 6 ms keystroke.

The seal, the transfer's walk and the count now read the engine's kept
copy in place; the refresh passes over a note whose row and version the
copy still matches, so the copy survives the pass; the transfer reads
the notes once, inside the free; and a transfer that moved no picture
rebuilds no view. A tick now decodes the open note not at all: 21-23 ms
flat on a file, 10-11 ms without the WAL checkpoint.

Closes B117
```

## Summary

A tick (a `SyncPass` and a `TransferPass`, every five seconds while a
note is open) and the keystroke after it decoded the open note's row
eight times — the seal, the refresh, the count after each pass, the
transfer's three walks, the next keystroke's merge — and the refresh
threw the kept copy away on every pass (a write that applies nothing
drops it). Four changes, all readers of what exists:

1. **The refresh skips an open note nothing reached**:
   `SyncEngine::kept_note_is_current` answers whether the row is stored,
   not tombstoned, byte for byte the kept copy's, and the copy at the
   session's version — compared as version vectors
   (`keepclone_document::same_version`), never as bytes; the account adds
   "no reset waits". Yes reads, imports and writes nothing, and the copy
   stays in the slot.
2. **A seal that does not cut reads the kept copy in place**
   (`Sealer::export_of`), only from `seal_owed`; a cutting seal, the fold
   and the re-seal decode the row.
3. **The transfer reads the notes once**: `blobs::free_unnamed` walks
   inside its transaction (kept-copy aware) and returns the walk
   (`Freed`, `NotesNaming`); the uploads and the download order read it.
4. **`Application::transfer` reprojects only when `undelivered_attachments`
   moved** (or either read failed).

A figure to count with: `SyncEngine::note_rows_decoded()` /
`Account::note_rows_decoded()` / `Application::note_rows_decoded()`;
every note-row decode in `keepclone-sync` goes through
`NoteRowDecodes`, and the uncounted `RecordDocument::from_local` is gone.

**Where to look first**: the version compare in the refresh's skip
(deviation below) and `seal.rs`'s split of `seal_as` into `export_of` and
`cut_of`.

### Deviations from the plan

**`keepclone-document` gains `same_version`** (outside the plan's file
list). A version's bytes follow the order its peers arrived in, so the
session and the copy of a note several devices wrote hold the same
version under other bytes; a byte compare decoded such a note three
times on every tick. The comparison belongs where the encoding is
known. Pinned at the document (eight fixed peers, forward against
reversed) and at the account (2-8 other devices, 0 decodes a tick), both
red under the byte compare.

The skip also requires the copy's version to equal the session's. By
bytes alone it has a hole: a pull writes the open note, the refresh
after it fails, the next keystroke merges the session into that row and
keeps the result as the copy — which then describes the row while the
session lacks the pull's edit, forever. The test for it
(`a_pull_a_failed_refresh_missed_reaches_the_session_after_a_keystroke`)
is red with the version compare removed. The skip is still decided by
the row, never by `take_received_records`. Details in `40-log.md`.

Smaller: `Application::note_rows_decoded()` added (T1 counts through the
application; not a message); T2 sits at the engine in
`keepclone-sync/tests/attachments.rs`; the counter is threaded through
the pull path as a parameter.

## Changes

```yaml
core/crates/keepclone-document/src/loro/version.rs:
  same_version: two versions compared as vectors (exported in lib.rs;
  Document::version's doc names it)
core/crates/keepclone-sync/src/engine.rs:
  NoteRowDecodes (the one counting decode), SyncEngine::note_rows_decoded,
  kept_note_is_current, KeptDocuments::describing; merge_edit and read
  decode through the counter; KeptDocument's doc names its readers
core/crates/keepclone-sync/src/seal.rs:
  Sealer carries the copy from seal_owed; seal_as -> export_of / cut_of
core/crates/keepclone-sync/src/blobs.rs:
  the one walk (notes_naming, NotesNaming, Freed); free_unnamed returns
  it; not_on_device reads it; addresses_by_note_recency gone
core/crates/keepclone-sync/src/transfer.rs:
  transfer_steps and download_missing read the free's walk
core/crates/keepclone-sync/src/{apply,fork,rebuild,account_records,
  compact,pass,fetch}.rs:  the counter plumbed to every note-row decode
core/crates/keepclone-sync/src/records.rs: RecordDocument::from_local gone
core/crates/keepclone-core/src/account/notes.rs: the refresh's skip
core/crates/keepclone-core/src/account.rs: Account::note_rows_decoded
core/crates/keepclone-core/src/application.rs:
  Application::note_rows_decoded
core/crates/keepclone-core/src/application/sync.rs:
  transfer reprojects only when the undelivered set moved
tests:
  keepclone-core/tests/application_sync.rs   T1, T3
  keepclone-core/tests/account_sync.rs       T4 (pull after a keystroke,
                                             failed refresh then keystroke,
                                             local delete unsent), T5a,
                                             many devices, 0 decodes a tick
  keepclone-document/tests/sync_surface.rs   versions equal whatever the
                                             peers' order; one edit behind
  keepclone-core/tests/keystroke_over_a_session.rs
                                             T7 guard, the tick measurement
  keepclone-core/tests/support/unreadable_note.rs
                                             break_note_once_rewritten
  keepclone-sync/tests/attachments.rs        T2 x2, T6 download order
  keepclone-sync/tests/account_records.rs    T5b cut while held open
docs:
  core/doc/architecture/sync.md, application-api.md, attachments.md,
  doc/toolbox.md
```

## Tests

The plan's definition of done, run on the branch (base 03ba6f2):

```yaml
cd core && cargo fmt --check:                          clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings:  clean
cd core && cargo test:  78 suites, 1187 passed, 0 failed, 44 ignored
release row:  4 passed. Ticks 1-5 -> 44-48 at N = 20: in memory (no
  WAL) the stall 9.5 -> 9.4 ms, first Edit 1.0x a steady one; on a
  file 21.5 -> 21.6 ms, first Edit 1.6x. Target met at N = 20.
grep -n "fn note_rows_decoded" ...:
  core/crates/keepclone-core/src/account.rs:354
  core/crates/keepclone-sync/src/engine.rs:640
git diff --stat c8c60b3 -- messages.rs core/bindings keepclone-storage
  mobile frontend:  not empty — B120's and B119's files, on main before
  this branch; against the branch point 03ba6f2 the same diff is empty
cairn context core/crates/keepclone-core/src/account/notes.rs:
  lists "A tick reads the open note from the kept copy"
```

**At N = 1 on a file two bounds are missed**, and neither is this
task's: the first keystroke after a tick is 3.6-5.1x a steady one (bound
2x), and the steady keystroke drifts 1.17-1.19 late/early. Both are the
first write after the pass's TRUNCATE checkpoint paying the log restart
(~4 ms) against a 1.2 ms keystroke — T055's; in memory it is 1.0x.

Tests T1-T7 were each seen red at the baseline or under their
mutations; every mutation and its output is in `40-log.md`. T7 (the
guard) runs in the ordinary suite: base ratio 3.49, 11.0 s alone in
debug; after, 1.05.

**For the maintainer's device batch (not a gate):** on the S23, a
200-line note open, type for two minutes through the ticks; no hitch
every five seconds. Host numbers do not carry to the phone; the shape
(no decode of the open row in a tick) does. Run on 2026-09-25, see
Device check.

## Documentation

- `core/doc/architecture/application-api.md`: the seal's paragraph now
  reads "A seal never reads the live session" (the copy is the row's
  document, not the session's); new trap "A tick reads the open note
  from the kept copy", binding the refresh, the seal, the transfer walk,
  the engine, the application's transfer and `same_version`, with what
  the skip rests on: the copy is exactly the decode of the bytes it is
  keyed to, and versions are compared as versions.
- `core/doc/architecture/sync.md`: the kept copy's readers, and the
  non-cutting seal that writes the row back unchanged.
- `core/doc/architecture/attachments.md`: the free's trap now says the
  walk is the free's and is handed out, never in; "reads the notes
  once" is true.
- `doc/toolbox.md`: the keystroke row names the tick measurement and the
  second guard.
- Left alone: `storage.md` (the checkpoint is T055's).

## Follow-up

### Findings to file

- **T055's term stands in the way on a file**: the file arm's stall is
  ~10 ms over the memory arm (the pass's `wal_checkpoint(TRUNCATE)` and
  the log restart the first write after it pays); at N = 1 it breaks the
  2x first-keystroke bound (3.6-5.1x).
- **Comparing versions by their encoded bytes is a general trap**: a
  version's encoding follows the order its peers arrived in. This task
  adds `keepclone_document::same_version`. The one other byte compare in
  `src/` is `keepclone-sync/src/records.rs` `rebuild_on_cut`
  (`SyncSurface::version(&record) != at_cut`: the same document before
  and after a replay; a false "wrote" there would owe an unneeded cut).
  Worth a check, and perhaps making the raw bytes harder to compare.
- **The closed notes' 6N decodes a tick** (the pass's reprojection and
  count, the transfer's walk and count, the keystroke's two): T027's.
- **`merge_edit`'s early return drops the kept copy** on any write that
  applies nothing; the refresh no longer reaches it, other no-op writes
  (a meta write that sets what is there, a strip that strips nothing)
  still cost the next keystroke a decode.
- **T027/T040's closed-note decodes**: restate's `not_on_device` walk
  and the reprojection per writing command. Whether T040 folds into
  T027 is the maintainer's decision.
- **B118**: a reopened note is built from its grown row.
- `write_note_removing_blob` and `write_copy_onto_note` still walk with
  `addresses_notes_name`, decoding the open note; rare commands, not a
  tick.

### Notes

- The branch is rebased onto b29e8dd (B119) and then 03ba6f2 (B130); no
  conflict. Tip 26eabe0, one commit.
- The "no reset waits" condition of the skip is a guard no test can turn
  red (a reset rewrites the row, which the byte and version checks
  already refuse); `40-log.md` says so.

## Device check

```yaml
date:    2026-09-25
by:      the maintainer
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
device:  the Galaxy S23
frames:  none kept
```

- **A 200-line note, two minutes of steady typing: PASS.** The caret at
  the note's end, typing through the five-second sync passes: no hitch
  or stutter every five seconds.
