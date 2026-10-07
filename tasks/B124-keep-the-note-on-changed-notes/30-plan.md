# Plan

Decided (lead, 2026-10-07, by P001): option 1, a core command. The rule
"do not trash the copy over a note that is gone or in the trash" is the
same on every platform, so it is the core's (P001 r3), as it already is
for *Keep the copy*. This task is core and mobile, and it is a message
change.

## Open to veto (defaults taken)

| # | Default | Why | Alternative |
| --- | --- | --- | --- |
| V1 | The command is `KeepNote { copy_id }`, beside `KeepCopyContent` | Names the button it serves, as its sibling does | `TrashCopy` |
| V2 | Refusals in `KeepCopyContent`'s order: `NoSuchNotice`; then the note, then the copy: `NoSuchNote` / `NoteInTrash`; none writes. `Done` otherwise | One order for both keep-ones, so the shell's `_namesEitherNote` arm and B123's `NoSuchNotice` arm serve both unchanged | Check the note only (a trashed copy would answer `Done` and offer an Undo for someone else's trash) |
| V3 | The account method sits in `keepclone-core/src/account/copies.rs` beside `keep_copy_content`, reusing its `noticed_note` and `unwritable`; dispatch in `application/rows.rs` | The notes domain's copy module; the two checks already exist there | A new module |
| V4 | `keepclone-sync` gains one primitive, `CheckedWrite::end_notice(copy_id)`, with no rule in it | The notice table is the sync crate's (`store::remove_notice`); today only `write_copy_onto_note` can end a notice inside the transaction, and a second transaction would reopen the race | Widen `write_copy_onto_note` (it would carry a write it does not make) |
| V5 | The copy's trash stamp is written as `keep_copy_content` writes the copy: `write_either` (its open session or its row), then `write_records`, in the same closure | The review holds the copy open; that path already handles both cases | — |
| V6 | A refusal after back is said on the page beneath; `NoteInTrash` reads "That note is in the trash." in `sync_words.dart` | Root rule "never fail silently"; the success path already speaks there; a re-read refusal after back is the path that reaches the sentence | Silent, with a comment |

## Analysis

Read at `484bc7cb`.

```yaml
core/crates/keepclone-core/src/application/notes.rs:49-64
  Trash: Done for a note already in the trash; never reads the other note
core/crates/keepclone-core/src/account/copies.rs:75-133
  keep_copy_content: checked_write; noticed_note -> NoSuchNotice;
  unwritable(note), unwritable(copy) -> NoSuchNote / InTrash
core/crates/keepclone-core/src/application/rows.rs:96-120  its reply
core/crates/keepclone-core/src/application.rs:
  272-279 notes_written; 403 dispatch; 690-722 moves_the_account
core/crates/keepclone-sync/src/checked.rs:254-277  write_records,
  write_copy_onto_note (which ends the notice); no end_notice
core/crates/keepclone-sync/src/store.rs:343-366  a purged copy's
  notice is forgotten with it, so a purged copy answers NoSuchNotice
mobile/lib/sync/copy_review_screen.dart:
  235-238 _deleteTheCopy: Trash then acknowledge (two commands)
  244-254 _keepTheCopy, _namesEitherNote: the arm to reuse
  295-307 _finish: both refusal branches return on !mounted
mobile/lib/core/core_sync.dart:107-119
mobile/lib/sync/sync_presence.dart:118-130
```

## Implementation strategy

Core: `Account::keep_note(copy_id)` runs V2's checks, V5's write and
`end_notice` in one `checked_write`; its result enum mirrors
`KeptCopy`. The application maps it onto `Reply::Done` /
`Reply::Refused`, lists `KeepNote` in `moves_the_account`, and in
`notes_written` names the copy (the note is not written).

Shell: `CoreSync.keepNote`, `SyncPresence.keepNote` (re-reads the
notices whatever the answer, as B123 made the other two). The review's
*Keep the note* sends it with `rereadOn: _namesEitherNote` and
`afterwards: _sayCopyTrashed`. B123's catch of `NoSuchNotice` after a
landed trash is removed: the one command refuses before writing, so
B123's general arm covers it.

## Files to modify

```yaml
core:
  crates/keepclone-core/src/application/messages.rs  Command::KeepNote
  crates/keepclone-core/src/application.rs  dispatch, moves_the_account,
    notes_written, the exhaustiveness arm
  crates/keepclone-core/src/application/rows.rs  the reply
  crates/keepclone-core/src/account/copies.rs  keep_note
  crates/keepclone-sync/src/checked.rs  end_notice (V4)
  crates/keepclone-core/tests/application_copies.rs  outcome tests
  crates/keepclone-core/tests/application_checked.rs  the race tests
  doc/architecture/application-api.md  the copy section (≈ 1580-1600)
  doc/slices/application/application.md  list src/account/copies.rs
bindings: mobile/packages/keepclone_core (regenerated, never by hand)
mobile:
  lib/core/core_sync.dart, lib/sync/sync_presence.dart
  lib/sync/copy_review_screen.dart  _deleteTheCopy, _finish, class doc
  lib/sync/sync_words.dart  NoteInTrash
  test/sync/copy_notice_test.dart  the World answers KeepNote; claims
  test/sync/sync_words_test.dart
  doc/architecture/sync.md  the table (≈ 318-327), Keep the note's
    paragraph (≈ 336-340), the refusal paragraph (≈ 355-359)
```

## Tests (claims, each seen red first)

Core:
- `KeepNote` over a live note and copy trashes the copy, ends the
  notice and leaves the note as it was.
- Each refusal writes nothing: no notice (`NoSuchNotice`), the note not
  held, the note in the trash, the copy not held, the copy in the trash.
  The notice still stands after a note or copy refusal.
- The race, beside a parked pass page as `application_checked.rs` does
  for `KeepCopyContent`: the note's trash from the other device landing
  between the review's read and the press refuses `NoteInTrash` naming
  the note and writes nothing; the command landing first keeps the note.
- A second `KeepNote` for the same copy is told `NoSuchNotice`.

Mobile:
- *Keep the note* sends `KeepNote` for the copy and nothing else (no
  `Trash`, no `AcknowledgeNotice`).
- Note trashed before it lands: no copy trashed; the copy alone with
  *Got it*; no sentence.
- Copy trashed before it lands: the notice alone; no "Copy moved to
  trash", no Undo.
- Copy purged before it lands: B123's close.
- A refusal after back is said on the page beneath.
- `NoteInTrash` has its own sentence.

## Boundaries

- **First assumption: B111 and B114 have landed.** Both regenerate the
  bindings; this task is a message change and lands alone in the
  message slot after them, regenerating on top of theirs. Never merge
  two regenerations by hand.
- B123 lands first and owns the `NoSuchNotice` arm; do not change it.
- Do not touch `KeepCopyContent`, `AcknowledgeNotice`, `Trash`, or the
  `KeptCopy` refusals. No rule goes into `keepclone-sync`: only V4's
  primitive.
- Do not touch `_onEvent` (Local stays ignored), `_read`, or `_Review`'s
  layout.
- ADR-0027's 2026-09-24 revision ("keep the note trashes the copy and
  then acknowledges it") stays true in one write; no ADR edit.
- Shared mobile files: `copy_review_screen.dart`,
  `copy_notice_test.dart`, `sync.md` with B123, B125, B150;
  `sync_words.dart` with B123. Landing order: B125, B123, B124, B150.

## Definition of done

From `core/`: `cargo fmt --check`,
`cargo clippy --all-targets -- -D warnings`, `cargo test`. The bindings:
`cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen
generate`, then that package's `fvm flutter analyze` and
`fvm flutter test` (`doc/toolbox.md` rows). From `mobile/`:
`fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`. And
`cairn arch check`.

Device step: implied. The APK carries a new core library, so the lead's
device batch cross-builds it (`doc/toolbox.md`'s `cargo ndk` row) and
opens one review with *Keep the note*.

Assumptions: `Failure::NoteInTrash` and `Failure::NoSuchNotice` exist;
no Dart outside `lib/core/` names a `Command` case for this.

## Risks

- `notes_written` naming the note too would raise a `Local` change on
  a note nothing wrote; the review ignores it, an editor would not.
