# Result: B111

## Commit

`9b6f86b7` on `fix/B111-caret-on-the-new-item-after-return`, rebased
onto main `e0c09c62` without conflicts (earlier bases `484bc7cb`, and
first `37bf1931`). Committed by this session under the lead's permission.

```text
fix(editor): keep the caret on the new item when another device edits at once

A return, a join or a row value with a line break drew the caret the
core answered as a bare offset. An edit from another device that landed
between that answer and the read moved the text under it, so the caret
went into the item above and the next letters with it.

The core now holds a marker at the caret it answers, one per open note,
and Reply::Edited carries its token (anchor_id). The checklist editor
draws where that marker stands, and the bare offset only when there is
no marker (ADR-0043 r5). Bindings regenerated; the golden path fixture
gains the field.

Closes B111
```

## Steps the lead took over

- The status changes (`roady task start`, `roady task review`): not run.
- The store commit of this log and result: the lead's.
- The commit in the worked repository: made here, with the lead's
  permission.
- The device check: not run (the emulator is held by another task).

## Summary

A1, as the maintainer decided on 2026-10-03, with V1-V9 as written.
`edited()` in the core anchors the caret it answers on the document as
the operation left it and answers the token in `Reply::Edited.anchor_id`.
The core keeps one such marker per open note; each answer drops the
previous one. The shell keeps the token beside `_answeredCaret` by
B103's rule, resolves it at the reconcile and draws that; it falls back
to the bare answer when there is no token or the core refuses it.

Where to look: `edited()` / `hold_answered()` in `editor.rs`;
`_answered`, `_answeredNow` and the notOpen path in
`open_note_editor.dart`; the fake's `_resolved` in the checklist test.

## Acceptance Criteria

- **Return, line added above, caret on the new row with the focus; red
  on today's code.** `note_checklist_body_test.dart`, "a return, then a
  line added above: the new row has the caret and the focus". On the
  old shell with the new bindings: failed, `Expected: true, Actual:
  <false>` on the new row's focus (the bare 11 lands in `br|ead`). With
  the change: passes.
- **Join with a line removed above; row value with a line break and a
  line added above.** "a join, then a line removed above …" and "a row
  value with a line break, then a line added above …": both failed on
  the old shell (`Expected: true, Actual: <false>` on the target row's
  focus; the bare 10 is the start of `jam`, the bare 9 the start of
  `bre`), both pass now.
- **A line that landed before the return was served still leaves the
  caret on the new row, green before and after.** "a line that landed
  before the return was served …": passed on the old shell and passes
  now (the answer is already 15; the marker does not move it).
- **Core tests: carried across a change after the answer; not moved
  twice by one absorbed before.**
  `the_caret_a_return_answers_is_carried_across_an_insertion_after_it`
  (answer 11, resolves to 15 after `tea\n` lands) and
  `the_caret_a_return_answers_after_an_absorbed_insertion_moves_once`
  (answer 15, resolves to 15, not 19). With the plan's three others:
  `an_answered_token_is_refused_once_the_next_edit_has_answered`,
  `closing_the_note_drops_the_caret_its_last_edit_answered`,
  `an_edit_that_answers_no_caret_answers_no_token`. All five green, and
  20 of 20 runs of the 13 tests matching `answer` in
  `application_editor`. They cannot run on the base: `anchor_id` does
  not exist there.
- **B103's tests and editor.md's "which answers count" stay true.**
  B103's return, join and keyboard-return tests pass unchanged (the
  fake's answered marker moves by `carry`, apart from `rebase`, so their
  `rebase = (_) => 0` keeps its claim). The section "The caret after a
  checklist operation is the core's answer" gains a paragraph on the
  token; nothing in it became false.
- **Gates clean for every component touched.** See Tests.
- **V5, the fallback to the bare answer** (review round 1). "a marker
  the core refuses: …" and "an answer with no marker: …": a return
  answered at 11 with the held anchor forced into `milk`. Both draw the
  new row with the focus and the caret at 0. Under the reviewer's
  mutation (`_answeredNow` returns null on `CoreRefused`), the refused
  case fails with `Expected: true, Actual: <false>` (1 of 90 in the
  file). The no-token case never reaches that line.

## Changes

- `core/.../application/messages.rs`: `Reply::Edited.anchor_id:
  Option<u32>`, with doc comments on it and on `caret`'s coordinates.
- `core/.../application/editor.rs`: `Editors.answered` (one token per
  note), `Editors::hold` (shared with `hold_caret`),
  `Editors::drop_answered`, `hold_answered()` called from `edited()`;
  `close_note` and `close_every_editor` drop the answered marker.
- `core/.../tests/application_editor.rs`: the five core tests.
- `core/.../fixtures/golden-path.json`: `anchorId` on both `edited`
  replies (`null`, `1`).
- `core/bindings/flutter/src/frb_generated.rs`,
  `mobile/packages/keepclone_core/lib/src/rust/**`: regenerated.
- `mobile/lib/notes/editor/open_note_editor.dart`: `_answeredAnchorId`,
  set in `_answered`, spent in `_answeredNow` at the reconcile, dropped
  on the notOpen path.
- `mobile/test/notes/editor/note_checklist_body_test.dart`: the fake
  answers a token with every caret, replaces it per answer, refuses a
  replaced or spent one, moves it by `carry`, and can refuse every
  answered token (`refusesAnswered`) or answer none (`holdsAnswered`);
  the six widget tests.
- `mobile/test/support/golden_path.dart`: decodes `anchorId`.
- `core/doc/architecture/application-api.md`,
  `mobile/doc/architecture/editor.md`: below.
- `doc/adr/0043-an-edit-is-counted-in-the-note-the-app-showed.md`:
  `built: full`, its `built_note` removed; `doc/adr/README.md`: the
  row says "Accepted, built".

## Tests

Branch figures are from `9b6f86b7`, after the rebase onto `e0c09c62`.
The base figures are from `37bf1931`. Main since then changed no Rust.
B156 added mobile tests; their count on main was not measured here.

| Check | Base `37bf1931` | Branch `9b6f86b7` |
|---|---|---|
| `cd core && cargo fmt --check` | — | clean |
| `cd core && cargo clippy --all-targets -- -D warnings` | — | clean |
| `cd core && cargo test --no-fail-fast` | 1461 passed, 0 failed, 54 ignored | 1465 passed, 1 failed, 54 ignored; the failure is below |
| `cd mobile && fvm dart format .` | — | 0 changed |
| `cd mobile && fvm flutter analyze` | — | No issues found! |
| `cd mobile && fvm flutter test` | 1736 passed | 1766 passed (this task adds 6) |
| `cd mobile/packages/keepclone_core && fvm flutter analyze` | — | No issues found! |
| `cd mobile && fvm flutter test tool/measure` | — | 5 passed before the rebase (debug library and release `second_device` from the shared target) |
| regeneration, run twice | — | md5 of every generated file identical after the second run (before the rebase; main changed no message since) |
| `git diff --stat e0c09c62 -- core/crates/keepclone-document …/view_log.rs mobile/lib/notes/editor/input frontend` | — | empty (checked at `484bc7cb`; main since changed only docs) |
| `cairn arch check` | — | no findings |
| `cairn adr check` | — | no findings |
| `cairn context mobile/lib/notes/editor/open_note_editor.dart` | — | lists the new trap |

The one core failure, in the full run on `9b6f86b7`, was a timing
check:

```text
test a_tick_costs_the_same_late_in_a_session ... FAILED
  the tick 10.69 ms -> 29.65 ms
thread 'a_tick_costs_the_same_late_in_a_session' panicked at
crates/keepclone-core/tests/keystroke_over_a_session.rs:456:5:
the tick late in the session costs 2.77 times the first
```

It types straight into the account (`Device`), not through the editor
code this task changed. The mobile suite was running at the same time.
Run again alone with `cargo test -p keepclone-core --test
keystroke_over_a_session`, it passed: 2 passed, 0 failed, 11 ignored.
It also passed in both earlier full runs on this branch.

No new test for a note without checkboxes: `_answered` reads no caret
there, and that line did not change.

## Device check

Open: the emulator is held by another task. To run on the branch's
debug APK (after the `cargo ndk` row, so the APK carries this core):

1. A checklist; a return at an item's end, a return in the middle of an
   item, typing into the new row, a backspace at a row's start (join),
   and a return the keyboard types as text. Each time the caret goes to
   the row the answer says: the new empty row, the tail row, the seam.
2. Phone and emulator on one account, synced, checklist `milk`,
   `bread`, `eggs`. On the emulator type `tea` as a new first item. On
   the phone put the caret at the end of `bread`, press return and at
   once sync the emulator. The phone shows the caret on the new empty
   row under `bread`, the keyboard stays up, and `butter` fills that
   row; `bread` is untouched.
3. The same with the emulator deleting `milk`; then a backspace at the
   start of `eggs` on the phone: the caret stays at the seam of
   `breadeggs`.

The race itself is a bridge round trip wide and cannot be timed by
hand; these steps check that the carry does no harm, not that it fires.

## Documentation

- `core/doc/architecture/application-api.md`: the vocabulary list and
  the session SD name `anchor_id`; a paragraph after "An anchor never leaves the core" on
  the answered marker (one per note, never refuses the edit, undo and
  redo the same); a new trap "The caret an edit answers is counted in
  the document, not in the view the edit named", binding `editor.rs`
  and `open_note_editor.dart`, naming ADR-0043 r5 (V8).
- `mobile/doc/architecture/editor.md`: "The caret after a checklist
  operation is the core's answer" says the caret is drawn through its
  token, and why it is never held again against `_view`.
- ADR-0043: `built: full`, its `built_note` removed (`schema.yml` asks
  for one where a part is missing, and none is now); its row in
  `doc/adr/README.md` says "Accepted, built". Nothing else in any ADR
  changed.

## Follow-up

- Noticed: `_rewind` (undo, redo) does not go through `_answered`, so
  an `_answeredCaret` a reconcile has not yet spent survives an undo,
  whose answer replaces the core's marker; the reconcile then draws the
  bare offset, as before this change. Needs a reconcile not to have run
  between the return and the undo.
- Noticed: a reconcile that returns early because the generation moved
  has already spent the answered token; the next reconcile draws the
  bare offset (V5's floor).
- Noticed: line 991 of `messages.rs` is 98 columns, and was already that
  long on the base. It is a doc comment on a message, so fixing it means
  regenerating the bindings (D040). Not changed here.
