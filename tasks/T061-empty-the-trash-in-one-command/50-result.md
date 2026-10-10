# Result — T061

Branch `refactor/T061-empty-the-trash-in-one-command`, rebased onto
main `6271aaa7`, one commit `86f316a7`. Committed by this session with the
lead's permission; the lead runs `roady task start`/`review` and commits
this file and the log in the store.

## Commit

```text
feat(notes): empty the trash, and act on a selection, in one command

A batch reached the core one note at a time, so each shell decided what
a refusal part-way through meant, and Empty trash was n Delete forevers,
each its own transaction. ActOnNotes now carries the selection and one
action, every note attempted by its single command's rules, and
EmptyTrash deletes every trashed note in one transaction, keeping and
naming a note with an unread change. One ActedOnNotes reply names each
note applied or refused, and the views follow once, so the list no
longer pauses around a batch.

Closes T061
```

## Summary

```yaml
core:
  Command::ActOnNotes { note_ids, action: NoteAction }:
    each note's single command sent through write(), every note
    attempted; the trash check and refusals are that command's (V4, V5)
  Command::EmptyTrash:
    Account::empty_trash, one checked_write sharing the sweep's walk;
    a quarantined note kept and named NoteHasUnreadChange; a note held
    open deleted (V1-V3)
  Reply::ActedOnNotes { applied, refused: Vec<NoteRefusal> } (V6)
  write_and_follow: NoteChanged for applied notes held open; nothing
    applied raises nothing
  single-note commands unchanged (V7)
shell:
  CoreNotes.actOnNotes / emptyTrash -> BatchOutcome; a batch refused
  whole is every note refused with that failure
  list batches, label sheet (list and editor) and Empty trash send one
  command each, with no view pause; act_on_selection.dart, RunOverNotes
  and _sendEach are gone; the drag keeps the pause
```

Where to look first: `application/notes.rs` (`act_on_notes`),
`account/notes.rs` (`delete_trashed`, `empty_trash`),
`application.rs` (`write_and_follow`), `trash_actions.dart`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| One command empties the trash, one acts on a set; each answers applied/refused with reason | `tests/application_empty_trash.rs` (7), `tests/application_act_on_notes.rs` (6); golden path `trash.json` steps 17 and 19 replayed through a real `Session` | All pass. The tests send `Command::EmptyTrash`/`ActOnNotes`, which do not exist at `7a590648`, so they cannot pass there |
| Partial outcome defined and pinned | `a_batch_whose_middle_note_is_gone_applies_to_the_others`, `a_pin_over_live_notes_and_a_trashed_one_pins_the_live_ones`, `every_note_sent_is_answered_once_whatever_the_action`, `a_note_with_an_unread_change_stays_and_is_named_and_the_others_go`, `a_fault_part_way_through_the_emptying_deletes_no_note` | Pass. The fault test fails against a mutation that empties in one transaction per note (log: earlier note gone), so it tests the one-transaction claim |
| Shell sends one command per batch and per Empty trash; no Dart loop; docs describe the new shape | `notes_list_selection_test.dart` ("sends one batch over the selection, no command per note"), `notes_list_label_test.dart` ("a tap is one batch, no command per note"), `trash_view_test.dart` ("a yes sends one EmptyTrash, naming no note, and redraws once"), `note_editor_screen_test.dart` (sheet sends one `ActOnNotes`); `grep -rn "actOnEach\|RunOverNotes\|_sendEach" mobile/lib` finds nothing | Each test asserts the command sent, not only the outcome. Docs: `notes-list.md` "A batch is one command, and the core says what each note did", its trash table and refusal paragraphs; `labels.md` SD; `application-api.md` |
| Product checks clean | below | All clean |

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs: ActOnNotes, EmptyTrash, NoteAction, NoteRefusal, ActedOnNotes; Failure docs
core/crates/keepclone-core/src/application.rs:           dispatch arms, moves_the_account, follow rule, re-exports
core/crates/keepclone-core/src/application/notes.rs:     act_on_notes, single_command
core/crates/keepclone-core/src/application/trash.rs:     empty_trash
core/crates/keepclone-core/src/account/notes.rs:         EmptiedTrash, delete_trashed (shared with sweep_trash), empty_trash
core/crates/keepclone-core/tests/application_{empty_trash,act_on_notes}.rs: new
core/crates/keepclone-core/fixtures/golden-path/trash.json: second note, batch trash, restore, Empty trash; views in manual order
core/bindings/flutter/src/third_party/.../messages.rs:  NoteAction stub (else it crosses opaque)
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/core/core_notes.dart:            BatchOutcome, actOnNotes, emptyTrash
mobile/lib/notes/list/notes_list_screen.dart: _run sends one ActOnNotes, no pause
mobile/lib/notes/list/trash_actions.dart:   one EmptyTrash; sentences for kept notes and a whole refusal
mobile/lib/notes/labels/{label_sheet_actions,open_label_sheet}.dart: no run parameter
mobile/lib/notes/editor/note_editor_screen.dart: _sendEach gone
mobile/lib/notes/list/act_on_selection.dart (+ its test): deleted
mobile/test/**: fakes answer ActOnNotes/EmptyTrash; FakeCoreClient.plainly; golden_path decoder cases; core_client_test batch tests
docs: application-api.md, notes-list.md, labels.md, editor.md, slices list/labels/editor
```

## Tests

```yaml
cd core && cargo fmt --check:                         clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:                 1848 passed, 0 failed, 60 ignored
wasm build + wasm clippy (keepclone-wasm):            clean
flutter_rust_bridge_codegen generate:                 ok; "randomly pick one" keys all single-name (Storage, Account, Enrolment, SecureStore)
cd core && cargo build -p keepclone-flutter:          ok
cd mobile && fvm dart format . / fvm flutter analyze: clean / no issues
cd mobile && fvm flutter test:                        2240 passed
mobile/packages/keepclone_core fvm flutter analyze:   no issues
cairn arch check:                                     no findings
emulator (emulator-5554, debug APK over the cargo-ndk release library, own stack keepclone-t061):
  - 30+ notes made; 16 selected and pinned (one Pinned section), labelled with a new label from the sheet (all 16 carry it), archived ("16 notes archived")
  - in Archive: 4 unarchived and Undo, 8 trashed and Undo, all as said
  - all 33 trashed; Empty trash asked once ("33 notes will be deleted…"); 2 s later "Nothing in Trash", sync icon "synced"; no error in logcat
  - whether the list redrew once and not per note cannot be seen on screenshots; it is pinned by the core's view-event tests and the widget tests' ViewCount counts
```

At the final tip `86f316a7`, on main `6271aaa7` (no conflict): cargo
fmt, clippy clean; `cargo test --no-fail-fast` 1848 passed, 0 failed,
60 ignored; `cargo build -p keepclone-flutter` ok; format 0 changed,
analyze clean; `fvm flutter test` 2244 passed; `cairn arch check` no
findings. The emulator step ran at the first tip, before review round
1, whose changes are a doc paragraph and a wrapped doc line.

Checks with outputs: `<scratchpad>/T061-cargo-test.txt`,
`T061-flutter-test.txt`, screenshots `T061-*.png` (session scratchpad).

## Device check

None owed: nothing here changes a layout.

## Documentation

Updated as listed under Changes. Left alone: the frozen `frontend/`,
ADRs (no decision changed), D036 (V10).

## Follow-up

None filed.

Noticed:
- `adb shell input text` keeps the first character in some fields and
  drops it in others; the toolbox's caution is accurate.
