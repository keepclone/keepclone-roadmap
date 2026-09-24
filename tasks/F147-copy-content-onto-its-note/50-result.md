# Result — F147

## Commit

```text
feat(sync): let the copy review keep the copy's content on its note

The copy review could keep both notes or leave the copy; the old
client's Keep mine, the outcome F127 now builds, had no core command:
every write named one note. KeepCopyContent { copy_id } writes the
note the notice names until it reads as the copy, moves the copy's
pictures onto it, deletes the pictures only the note had, trashes the
copy and ends the notice, in one storage transaction. The body is
written by a line diff, so shared lines keep their newline and a
concurrent edit in them; nothing of it is an undo step.

Closes F147
```

## Summary

One new `Command` variant, `KeepCopyContent { copy_id }`, and the three
layers under it:

- **document** — `editor::write_content` makes a note read as a `Note`
  value, built from the `Document` primitives (no trait or Loro change):
  the title rewritten only if it differs; the body by a line diff (an
  LCS over line texts; shared lines keep their `\n` and take the
  source's marks and attributes; each run of new lines is inserted
  after the run it replaces, then that run deleted); pinned, archived,
  colour and show-checkboxes set or cleared; labels made the source's
  set; pictures taken off and re-added one commit each in the source's
  order. Every commit is outside undo. `Session::write_content` wraps
  it for an open note.
- **sync** — `SyncEngine::write_copy_onto_note` stores both records,
  queues the delete of each dropped address no note names afterwards,
  and removes the notice, in one transaction.
- **core** — `Account::keep_copy_content` (new `account/copies.rs`)
  writes the note from the copy (less labels this device knows are
  purged) and the copy without pictures and trashed, each through its
  open session or a throwaway session over the stored note, then calls
  the engine. The application checks the ledger, then the note, then
  the copy (`NoSuchNotice`, `NoSuchNote`, `NoteInTrash`) before writing,
  and `write_and_follow` raises `NoteChanged { Local }` for every note a
  command writes (the note then the copy here).

Where to look first: `editor/content.rs` (the diff) and
`account/copies.rs` (which document each write lands on).

## Changes

```yaml
core/crates/keepclone-document/src/editor/content.rs: the content write
  and the line diff
core/crates/keepclone-document/src/editor.rs: the module and its export
core/crates/keepclone-document/src/session.rs: Session::write_content
core/crates/keepclone-document/tests/content.rs: twelve behaviour tests,
  the merges pinned in both peer orders
core/crates/keepclone-sync/src/engine.rs: write_copy_onto_note
core/crates/keepclone-sync/tests/attachments.rs: two engine tests on a
  real horizon fork
core/crates/keepclone-core/src/account/copies.rs: keep_copy_content
core/crates/keepclone-core/src/account.rs: the module
core/crates/keepclone-core/src/application/messages.rs: the variant and
  its documentation (what moves, what stays, refusals in order)
core/crates/keepclone-core/src/application.rs: moves_the_account, the
  write() arm, notes_written for the NoteChanged events
core/crates/keepclone-core/src/application/rows.rs: the handler, the
  ledger read, the per-note refusal
core/crates/keepclone-core/src/application/notes.rs: refused() made
  pub(super) for rows.rs
core/crates/keepclone-core/tests/application_copies.rs: twelve dispatch
  tests from a real horizon fork, and one on B088's deleted-elsewhere
  copy
core/bindings/flutter/src/frb_generated.rs, mobile/packages/
  keepclone_core/lib/src/rust/ (frb_generated.dart, messages.dart,
  messages.freezed.dart): regenerated only
core/doc/architecture/application-api.md, document.md, sync.md,
  attachments.md, core/doc/architecture.md: see Documentation
```

## Tests

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  exit 0
cd core && cargo test --no-fail-fast                  every result ok,
                                                      1135 passed (on 8d02935)
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm
    -- -D warnings                                    exit 0
flutter_rust_bridge_codegen generate (twice)          second run: 0 files moved
collision line                                        prints nothing
cd mobile && fvm dart format .                        0 changed
cd mobile && fvm flutter analyze                      No issues found
cd mobile && fvm flutter test                         All tests passed (1417)
cairn adr check                                       no findings
grep KeepCopyContent application-api.md, messages.rs  found
```

Red-before-green per test is in `40-log.md`. Nothing was checked on a
device: the shell does not send the command yet (F127).

## Documentation

- `application-api.md`: a section "Keeping a copy's content is one
  command, and moves the pictures" (the SD, why one command, what moves
  and stays, the note's record and history, no undo, the pictures, the
  refusals and which case each is); "A list command on an open note is
  an undo step" names this write as outside undo by its own session
  method; the events table says `NoteChanged` is raised for each note a
  command writes.
- `document.md`: the trap "A write the session makes on its own has to
  be kept out of undo" gains the fifth write; its binds are unchanged.
- `sync.md`: "Only the device behind the horizon forks" says how a copy
  is resolved onto its note (written, never imported).
- `attachments.md`: the horizon-copy section points at the command for
  a version kept from review (ADR-0014 §4).
- ADR-0027 and ADR-0014 are not edited: their text already says this.

## Follow-up

- None filed. The purged-label filter on the copy is untestable through
  any dispatch path today (`40-log.md`); it is kept on
  `set_note_label`'s rule.

## What F127 needs

```yaml
send:      KeepCopyContent { copy_id: notice.copyId }, with both notes
           still open as the review holds them; close both after
Done:      snackbar "Copy moved to trash", Undo = Restore { copy_id };
           the restored copy has no pictures and no notice
refusals:  NoSuchNotice ─ the notice is already gone (answered, or the
                          copy was deleted for good): close
           NoSuchNote(copy) / NoteInTrash(copy) ─ the notice-alone case
           NoSuchNote(note) / NoteInTrash(note) ─ the copy-alone case
           (both already drawn by B079's _Review); a DeletedElsewhere
           notice always answers NoSuchNote(note), so the review should
           not offer this outcome for one
events:    NoteChanged { Local } for the note, then the copy; the review
           re-reads only on Remote, so it does not redraw its own write
editor:    an Edit drawn before the write is rebased (an offset inside
           a replaced line lands where that line was) or ViewOutOfDate
words:     "Your edit becomes the note, and this copy goes to the
           trash." (the old client's); the class comment's "two
           outcomes and not three" goes
```
