# Plan — B087

## Analysis

```yaml
core, main at eeb7e5d:
  application.rs:344-411   write(): the writing commands. Every one on a
                           note goes to the account without reading the
                           note's standing, except DeleteForever
  application.rs:220-249   write_and_follow: a Refused reply raises no
                           event and reprojects nothing
  application.rs:650       moves_the_account: the one list of writing
                           commands dispatch branches on
  application/editor.rs:142-171  edit(): absorb_unseen, view check,
                           rebase, run. run() sends a text operation to
                           Account::edit_note and a picture operation to
                           attach_picture / remove_attachment
  application/editor.rs:197-217  undo, redo -> rewind -> edit_note
  application/editor.rs:433 note_id_of: the note a writing command names
  application/notes.rs:38-64  write_meta (SetPinned, SetArchived,
                           SetColour, Restore), trash(), set_label
  application/notes.rs:51-54  trash(): TrashedAt = now, with no read
  application/notes.rs:121-132  delete_forever reads the stamp through
                           Account::note + Standing::of and refuses with
                           NoteNotInTrash (B068). Account::note answers
                           the open session's note, so a pulled trash is
                           already in it
  account/notes.rs:781     apply_to_note: SetPinned, colour, labels AND
                           Restore all write through here, so a check in
                           the account layer would have to except Restore
serial handling (B068's finding, unchanged): one dispatch at a time,
  a pull only inside SyncPass, so a read of the stamp and the write that
  follows it in one command cannot be split by a pull
tests whose premise changes:
  tests/application_editor.rs:1249 an_edit_after_the_trash_leaves_the_
  stamp_at_the_trash: edits a trashed note and expects the edit
the Flutter binding:
  Failure crosses as generated code: core/bindings/flutter/src/
  frb_generated.rs and mobile/packages/keepclone_core/lib/src/rust/**.
  bindings/flutter/src/api.rs does not name Failure's variants and does
  not change. The wasm binding does not carry the message vocabulary
mobile, main at eeb7e5d:
  open_note_editor.dart _afterRefusal: every refusal but NoteNotOpen
    reconciles as `refused`; the reconcile drops the keystroke and
    redraws the field, and _show takes the stamp (F140)
  test/notes/editor/open_note_editor_test.dart:828, :925 refuse with
    Failure.internal(message: 'in the trash') where NoteInTrash belongs
  every Dart switch over Failure has a `_` arm (refusal_text.dart,
    sync_words.dart, attach_pictures.dart, note_editor_screen.dart,
    notes_list_screen.dart), so the new variant compiles without them
  doc/architecture/editor.md:418-421 "a keystroke in flight" names the
    refusal without a name
old client:
  note_repository.dart:766-781 trash(): a note already trashed keeps its
    stamp and reports no change. Its repository refused no edit; its
    editor was read-only from trashedAt
ADR-0013, revision 2026-08-11: "The stamp is written once, on the way
  in: trashing a note already in the trash leaves it alone and pushes
  nothing". The core breaks this today; this task makes it true
```

## Implementation Strategy

**One list decides which commands a trashed note refuses**, beside
`moves_the_account` in `application.rs`: `Edit`, `Undo`, `Redo`,
`SetPinned`, `SetArchived`, `SetColour`, `AddLabel`, `RemoveLabel`.
`write()` consults it before it dispatches. For a command on the list
it reads the note through `Account::note` and `Standing::of` (the read
`delete_forever` makes); a note with `trashed_at` answers
`Failure::NoteInTrash { note_id }` and nothing runs. A read that fails
decides nothing: the command runs and answers as it does today, so a
missing note still answers `NoSuchNote` and a live note that is not
open still answers `NoteNotOpen`.

**A second trash is a no-op in `trash()`**: it reads the stamp the same
way and answers `Done` without writing when the note is already
trashed. `Done` and not a refusal, because the person's intent already
holds, the old client and ADR-0013 both say so, and a refusal would put
"could not be moved to the trash. Try again." on the list for a note
that is in the trash.

The variant sits beside `NoteNotInTrash` on `Failure`, documented with
the commands it answers and the race that reaches it. The bindings are
regenerated. On the shell, only the two `F140` tests change their
stand-in to `Failure.noteInTrash`, and `editor.md` names it.

Rejected on the way:

- **The check in `Account` (`edit_note`, `apply_to_note`).** Restore
  writes through `apply_to_note`, so the check would need an exception
  there; and B068 put the trash rules in `application/`, not in the
  facade's record API. The account layer, the sync engine and the
  document crate do not change.
- **A check at the head of each command** (`edit`, `rewind`,
  `set_label`, and three `write_meta` arms). Eight copies of one rule,
  and a command added later would not be in any of them.
- **Refusing `MoveNote`.** A drop raced by a pulled trash would say
  "That note could not be moved. Try again." for a card that has left
  the view; the rank changes nothing the trash shows, and a restored
  note lands where the person dropped it.
- **A refusal for a second `Trash`** (see above).

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  Failure::NoteInTrash { note_id }, beside NoteNotInTrash, documented
core/crates/keepclone-core/src/application.rs:
  the list of commands a trashed note refuses, and write() reading it
core/crates/keepclone-core/src/application/notes.rs:
  trash() writes nothing for a trashed note; its doc says why
core/crates/keepclone-core/tests/application_editor.rs:
  the editor's refusals, the pulled trash, restore-then-edit, the undo
  step kept; the test at :1249 replaced (its premise is the bug)
core/crates/keepclone-core/tests/application.rs:
  the list commands refused, the commands still answered, the second
  trash
core/doc/architecture/application-api.md:
  the notes block (the refusal on each command it covers, Trash of a
  trashed note), a paragraph beside "DeleteForever refuses a note that
  is not in the trash", and the editor session's commands
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated, never edited by hand
mobile/test/notes/editor/open_note_editor_test.dart:
  Failure.internal(message: 'in the trash') -> Failure.noteInTrash(...)
mobile/doc/architecture/editor.md:
  "a keystroke in flight" names NoteInTrash
```

## Task Checklist

- [ ] Baseline, before any edit: the core gate and the mobile gate
      below, and the count of core tests.
- [ ] Add the variant; write the core tests; see each go red against
      today's code for the reason it names.
- [ ] The list and `write()`'s check; the editor and list tests go
      green.
- [ ] `trash()`'s no-op; the second-trash test goes green.
- [ ] Replace the test at `application_editor.rs:1249`; find any other
      core test that writes into a trashed note and change it only
      where its premise is the bug.
- [ ] Document the variant on `Failure` and in `application-api.md`.
- [ ] Regenerate the bindings; run the collision check.
- [ ] The two mobile tests name the variant; `editor.md`.
- [ ] Apply each mutation below to the finished code; each must go red.
- [ ] The whole done gate.

## Load-bearing tests (the claim; the mechanism is the executor's)

| claim | mutation that must turn it red |
| --- | --- |
| a text edit to a note trashed here is `NoteInTrash`, and the note reads as before | drop `Edit` from the list |
| a note trashed on another device and pulled while open refuses the next edit | take the stamp once, at `OpenNote`, and check that |
| restored, the same edit applies | invert the stamp test (refuse live notes) |
| an undo step made before the trash is refused while trashed and undoes once restored | drop `Undo` from the list; or let a refusal spend the step |
| `AttachPicture` and `RemoveAttachment` on a trashed note are refused, nothing stored | route picture operations around the check |
| `SetPinned`, `SetArchived`, `SetColour`, `AddLabel`, `RemoveLabel` on a trashed note are refused, the note unchanged | drop one of them from the list (one row each) |
| a refusal raises no event | answer the refusal as `Done` |
| `Restore`, `DeleteForever`, `MoveNote` and `Note` on a trashed note answer as today | put `Restore` on the list |
| a live note that is not open still answers `NoteNotOpen` to an edit; a missing note `NoSuchNote` | answer a failed read with `NoteInTrash`, or refuse on a failed read |
| a second trash keeps the first stamp and the next pass pushes nothing for the note | remove the no-op from `trash()` |
| the editor drops a keystroke refused `NoteInTrash` and shows the note's text (F140's test, renamed) | let `_afterRefusal` skip the reconcile for `Failure_NoteInTrash` |

## Boundaries

- No other `Command`, `Reply` or `Failure` change, and no field rename
  (`bindings.md`: a renamed field is an analyzer error at every site).
- `account/`, `keepclone-sync`, `keepclone-document` do not change. No
  new storage transaction. What a pass merges into a trashed note is
  ADR-0013's and stays as it is.
- `Restore`, `DeleteForever`, `MoveNote`, the views, the label commands
  (`TrashLabel`, `PurgeLabel`, ...) and the purge answer as today.
- `core/bindings/flutter/src/api.rs` and the wasm binding do not change;
  generated files come only from the generator.
- Mobile: no change under `lib/`. No new sentence and no new mapping
  (V8). Only the two tests and `editor.md` move.
- ADR-0013 is not edited: its revision already says what this task
  makes true.
- `B081` is not started here, and no edge is written into it.
- Never commit, never push.

## Definition of done

```sh
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 \
  | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                                          # prints nothing
cd core && cargo build -p keepclone-flutter               # builds
cd mobile/packages/keepclone_core && fvm flutter analyze  # no issues
cd mobile && fvm dart format .                            # 0 changed
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -c "Failure_NoteInTrash" \
  mobile/packages/keepclone_core/lib/src/rust/frb_generated.dart   # > 0
grep -n "NoteInTrash" core/doc/architecture/application-api.md     # > 0
grep -rn "message: 'in the trash'" mobile/test                     # nothing
grep -n "fn an_edit_after_the_trash_leaves_the_stamp_at_the_trash" \
  core/crates/keepclone-core/tests/application_editor.rs           # nothing
git diff --stat -- core/crates/keepclone-core/src/account \
  core/crates/keepclone-sync core/crates/keepclone-document \
  core/bindings/flutter/src/api.rs mobile/lib                      # empty
```

The generator runs `cargo expand`, so it inherits `CARGO_TARGET_DIR`;
set it to the target the worktree already has, or the first run builds
a fresh one.

## Open to veto

The maintainer was away; each default below was taken so the task
could be planned. None changes an ADR.

| # | default taken | the other way |
| --- | --- | --- |
| V1 | the name `NoteInTrash { note_id }`, beside `NoteNotInTrash` | `NoteTrashed`; `TrashedNote` |
| V2 | `Trash` of a trashed note: `Done`, nothing written, the first stamp kept (ADR-0013 r2026-08-11, the old client) | refuse with `NoteInTrash`; then the list, the editor's leave and the copy review each need a mapping so they do not say "Try again" |
| V3 | `MoveNote` stays allowed on a trashed note | refuse it; a drop raced by a pull then says "That note could not be moved. Try again." |
| V4 | `SetArchived` is refused: Keep's trash offers no archive, and an archive flag set in the trash decides where a restore lands | allow it, as a register the trash does not show |
| V5 | every `Operation` is refused, `CaretMoved` included, so the rule has no exception | answer `CaretMoved` unchanged, since it writes nothing |
| V6 | the check lives in `write()`, one list; the account layer does not change | in `Account::edit_note` and `apply_to_note`, with Restore excepted |
| V7 | the trash check runs before the command's own: an edit to a trashed note that is not open answers `NoteInTrash`, not `NoteNotOpen` | the session check first; the shell reopens and then meets `NoteInTrash` anyway |
| V8 | no new shell sentence: every way the shell reaches the refusal is the pull race, and F140's lock and "This note was moved to Trash." already say why. The cost: a `#` label or a picture raced by a pulled trash says its own "could not ... Try again." | map `Failure_NoteInTrash` to silence in the picture, label and list sentences |
| V9 | `depends_on` F139 and F140 (the tests it renames); `B081` follows in the milestone order | — |

## Risks

- **The read costs a whole note per keystroke.** `Account::note`
  builds the open session's note. Every edit already reprojects the
  open views, so this is expected to be small beside it; if the
  host measure (`fvm flutter test tool/measure`) moves by more than
  noise, say so in the result rather than add a cheaper accessor to the
  document crate (a boundary).
- **The regeneration moves more than the new variant** (generator
  drift): the diff of `mobile/packages` and `frb_generated.rs` shows
  only `NoteInTrash` additions and the index shift they cause.
- **A core test outside the two files writes into a trashed note** on
  purpose (a label or sync test): change it only where its premise is
  the bug, and name each one in the log.
- **`F141` is at review** and touches the editor's bottom bar and its
  tests, not the two tests renamed here; a rebase conflict there is
  textual.
