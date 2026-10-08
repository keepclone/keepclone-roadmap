# B187 — result

## Commit

Committed under the lead's passed-on permission, on
`fix/B187-delete-forever-over-an-unread-restore`, cut from main
`f9a6ec26`. Tip: `4c3c7f6b66ecce41c3f8e5078fb11106d83f958a`.

```text
46ede88e fix(notes): keep a note in the trash while another device's change is unread
         (Closes B187: the core gate, the message, the bindings, the core
         tests, application-api.md, deletion.md, ADR-0024)
c1407b64 fix(notes): say why a note changed elsewhere was not deleted forever
         (B187 in the body: the shell's sentences, their tests, notes-list.md)
4c3c7f6b66ecce41c3f8e5078fb11106d83f958a fix(editor): say why delete forever from the editor left the note
         (B187 in the body: review round 1's finding)
```

Steps the lead's brief took over: the status changes (`roady task
start` was the lead's; `roady task review` was not run), the commit
(made here, as the brief allows), and the store commit (this file and
the log are left uncommitted for the lead).

## Summary

`Account::delete_forever` reads the quarantine after the trash check,
inside the `checked_write` that would tombstone, and answers
`DeletedForever::HasUnreadChange` with nothing written. The application
maps it to the new `Failure::NoteHasUnreadChange { note_id }`. The shell
says V4's sentences for one card and for Empty trash. The editor's
Delete forever on a trashed note gets its own answer,
`WayOutAnswer.unreadChange`, and says the one-card sentence over the
screen beneath. That sentence is one constant in `say_why_disabled.dart`,
used by both. Where to look first: `account/notes.rs` `delete_forever`;
`trash_actions.dart` `_actOn` and `_sentenceForRefused`;
`open_note_editor.dart` `_asked` and `note_editor_screen.dart`
`_confirmDeleteForever`.

## Veto table

| # | Taken? |
|---|---|
| V1 | As written: after the trash check, same transaction. |
| V2 | As written: a new `Failure`; bindings regenerated. |
| V3 | As written: quarantine rows only. |
| V4 | As written. **The sentences are the lead's decision; the maintainer has not reviewed them.** |
| V5 | As written: no change, no test. |
| V6 | As written: ADR-0024 revised and binds `account/notes.rs`; ADR-0013 untouched. |
| V7 | As written: the notes-list sentence corrected. |

## Acceptance Criteria

- **AC1, the restore survives** — `application_delete_forever_held.rs`
  `a_delete_forever_over_a_restore_held_unread_sends_no_delete`: the
  phone holds the newer device's restore in its quarantine; Delete
  forever, two phone passes, one pass of the newer device. No DELETE
  of the note was sent, every row on the account is live, the newer
  device reads the note out of the trash, and the reply is
  `NoteHasUnreadChange`. **Red on the base** (variant present, no gate):
  `left: 1, right: 0` on the DELETE count. Green with the change.
- **AC2, a note with no held row is still purged** —
  `a_note_with_no_held_row_beside_a_held_one_is_still_deleted_forever`:
  same device, a second trashed note: `Done`, one DELETE, only a
  tombstone on the account, the held note still in the trash. Green on
  the base too (a guard). Every existing delete-forever test stays
  green (the full run below).
- **AC3, what the device shows** — core:
  `a_refused_delete_forever_leaves_the_note_in_the_trash_as_read_here`:
  the Trash view lists the note, Notes does not, the quarantine count
  is still 1, no undelivered work, the device holds the note. **Red on
  the base** (the Trash view is empty). Shell, `trash_view_test.dart`:
  one card (`a note changed elsewhere in a way this device cannot read
  is kept, and says why`), Empty trash with one and with two such
  notes: all three **red on the base**, green with the change. Mixed
  with `SignedOut`, and mixed with another refusal: guards, green on
  both. Editor, `note_editor_screen_test.dart`: "Delete forever refused
  over a change this device cannot read closes the editor, and the
  screen beneath says why". It checks one DeleteForever sent, the editor
  closed and the sentence shown. **It fails with `_asked`'s new branch
  disabled** (the sentence is not found); green with the branch.
- **V1's order** — `a_held_note_outside_the_trash_answers_that_it_is_not_in_the_trash`.
  Can-fail check: the gate moved above the trash check made this test
  fail (`NoteHasUnreadChange` instead of `NoteNotInTrash`); reverted.
- **AC4, docs** — `application-api.md` heading "A Delete forever waits
  for a change this device cannot read", with a `trap:` block binding
  `account/notes.rs`; `cairn context` on that file now lists the trap
  and ADR-0024. ADR-0024 Revisions entry dated 2026-10-09. `cairn adr
  check` and `cairn arch check`: no findings.

## Changes

```yaml
core/crates/keepclone-core/src/account/notes.rs: the gate, the variant
  HasUnreadChange, delete_forever's doc
core/crates/keepclone-core/src/application/notes.rs: the mapping, doc
core/crates/keepclone-core/src/application/messages.rs:
  Failure::NoteHasUnreadChange and its doc
core/crates/keepclone-core/tests/application_delete_forever_held.rs:
  C1-C4, a file of its own so B183's sweep file is not touched
core/bindings/flutter/src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/notes/list/trash_actions.dart: the one-card arm, the Empty
  trash sentences, docs
mobile/test/notes/list/trash_view_test.dart: the fake core refuses a
  held note; five widget tests
mobile/lib/notes/editor/widgets/say_why_disabled.dart: the one-card
  sentence as one constant, and the editor's way to say it
mobile/lib/notes/editor/open_note_editor.dart: WayOutAnswer.unreadChange,
  answered by _asked for that refusal alone
mobile/lib/notes/editor/note_editor_screen.dart: Delete forever says it
  over the screen beneath; the trash's Delete treats it as refused
mobile/test/notes/editor/note_editor_screen_test.dart: the fake refuses
  DeleteForever on demand; one widget test
mobile/doc/architecture/editor.md: the way-out table names it
core/doc/architecture/application-api.md: the command table row, the
  DeleteForever entry, the new section
doc/architecture/deletion.md: one sentence in Purging, linking it
mobile/doc/architecture/notes-list.md: the Empty trash row, the new
  refusal and its sentences, V7's correction
doc/adr/0024-unapplicable-records-are-quarantined.md: revised, binds,
  the Revisions entry
```

## Tests

All outputs are in the session scratchpad, prefixed `B187-`.

```yaml
core:
  cargo fmt --check: clean (B187-fmt.txt)
  cargo clippy --all-targets -D warnings: clean (B187-clippy.txt)
  cargo test --no-fail-fast: 1543 passed, 0 failed, 55 ignored
    (B187-cargo-test.txt; B206 reported 1539, plus the 4 new tests)
  the new file, 20 runs: 20 of 20 green (B187-twenty.txt)
  red on the base: B187-red.txt; V1's order check: B187-order.txt
bindings:
  flutter_rust_bridge_codegen generate, twice: md5 lists identical
    (B187-md5-1.txt, B187-md5-2.txt); mobile/.fvmrc unchanged
  'randomly pick one': only the four known names (Account, Enrolment,
    Storage, SecureStore); the perl filter prints nothing
  (all on c1407b64; 4c3c7f6b66ecce41c3f8e5078fb11106d83f958a changes no file under core/, so the core
  gate was not run again)
mobile, at 4c3c7f6b66ecce41c3f8e5078fb11106d83f958a:
  fvm dart format .: 0 changed (B187-format2.txt)
  fvm flutter analyze: no issues (B187-analyze2.txt)
  fvm flutter test: 1870 passed, all (B187-flutter-test2.txt)
  red on the base: B187-shell-red.txt (3 failed); the editor test's
    mutation: B187-editor-mutation.txt (1 failed)
cairn adr check, cairn arch check: no findings
not run: no device step (the plan names none)
```

`a_tick_costs_the_same_late_in_a_session` (T088) did not fail.

## Documentation

Updated as listed. Left alone: ADR-0013 (V6); `sweep_trash`'s doc (B183's
area, and already true); `confirm_delete_forever.dart`.

## Follow-up

- **The lead names ADR-0024's new Revisions entry and V4's sentences to
  the maintainer at the accept.**
- None filed.
