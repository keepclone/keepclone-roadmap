# Result

## Commit

Committed on `feat/F124-show-a-copy-is-a-copy`, tip `9436ff80` (the
lead's permission; not pushed). Rebased onto `b2bd3f89` (T047) from
`1bf6febe`: no git conflict; every Card and Note reply in the six
golden-path walks gained `"copyNotice": null`, amended into the commit.
Rebased again onto `ea74b9fa` (T057) from `d6f3cb87`: no conflict; the
review's test of the both-sides rule amended in.

```text
feat(notes): say on both cards and in the editor which note is a kept copy

After Not now hid the banner, nothing on screen told a kept copy from
the note it was made from, so a person could edit or trash the wrong
one. While the notice stands on this device, the core now marks the
copy's card "Kept copy" and its note's "Has a kept copy", as a filled
chip leading the label strip, and the copy's editor says why under its
title, with Open the note while the note is still here. The marks
follow the notice, so every answer to the review ends them; an open
view redraws when the notices move, since ending one writes no note.
Card and Note carry the mark, so the binding is regenerated.

Closes F124
```

Steps the lead took over: `roady task start`, `roady task review` and
every store commit; the code commit was made here with its permission.

## Summary

The core answers the mark; the shell draws it and works nothing out.

```yaml
messages:
  Card.copy_notice: Option<CardCopyNotice>   # KeptCopy | HasKeptCopy
  Note.copy_notice: Option<CopyNotice>
  CopyNotice: { cause: NoticeCause, note_id: Option<String> }
core:
  read: the ledger once per answer (rows.rs kept_copies, copy_notice_of),
    as the pictures' standing is; a note both copy and note is KeptCopy
  views: Current and Reading carry the marks; Reading::serves walks every
    note when they moved, since ending a notice writes no note
  events: AcknowledgeNotice raises NoteChanged for an open copy
mobile:
  card: a chip first in the label strip, secondaryContainer fill, outline
    in the fill's colour at the label width, so labelChipSize predicts it;
    outside the three-label budget; not a control
  editor: one line under the title (bodySmall, onSurfaceVariant) and
    Open the note while note_id is set; pushes the note's editor, back
    returns, the copy re-reads on return; drawn and live on a locked note
```

Where to look first: `application.rs` (`serves`, `project`,
`notes_written`), `rows.rs` (the two ledger readers),
`note_card.dart`/`note_card_metrics.dart` (the chip and its box),
`note_editor_screen.dart` (`_openTheNote`, the lock's `Listener`).

## Acceptance Criteria

- **The copy's card is marked while the notice stands, after Not now
  too; other notes are not.** Under V3 both the copy and its note are
  marked, every other note not. Core:
  `the_copys_card_is_marked_kept_and_the_notes_card_has_a_kept_copy`,
  `the_trash_marks_a_copy_in_it`,
  `a_device_holding_no_notice_marks_neither_card`, and
  `a_copy_that_another_copy_was_made_from_is_marked_as_a_kept_copy`
  (a copy forked again is `KeptCopy`, its note `HasKeptCopy`, the second
  copy `KeptCopy`; with `kept_copies` preferring `HasKeptCopy` it fails,
  left `HasKeptCopy`, right `KeptCopy`, and only it). Shell:
  `notes_list_copy_mark_test.dart` — the two marks and none on a third
  note; `Not now leaves both marks`. Two list tests fail with the chip
  not drawn.
- **Answered, the mark goes; an undo from the trash does not bring it
  back.** `an_acknowledgement_redraws_both_cards_of_an_open_view_unmarked`
  (a `ViewChanged` covering both cards, then no mark),
  `keeping_the_note_unmarks_both_and_restoring_the_copy_does_not_mark_it`,
  `keeping_the_copys_content_unmarks_both`; shell `Keep both takes both
  marks away`. *Got it* and *Dismiss this notice* are the same
  `AcknowledgeNotice`. With the marks left out of `Reading::serves` the
  first two fail.
- **The editor says it is a kept copy by its cause, offers the note
  while it is here, and nothing when it is gone.** Core:
  `a_horizon_copy_reads_its_cause_and_the_note_it_was_made_from`,
  `a_copy_of_a_note_in_the_trash_still_reads_the_notes_id`,
  `a_copy_of_a_note_deleted_for_good_here_reads_no_id`,
  `a_copy_of_a_note_deleted_elsewhere_reads_its_cause_and_no_id`,
  `a_copy_in_the_trash_still_reads_its_notice`,
  `the_note_a_copy_was_made_from_and_an_ordinary_note_read_no_notice`,
  `an_acknowledged_copy_reads_no_notice_and_its_open_editor_is_told`.
  Shell: `note_editor_copy_notice_test.dart`, 8 tests — each cause's
  sentence, no button without an id, none on an ordinary note, Open the
  note opens the note and back returns, back from a delete forever
  drops the button, a trashed copy's button opens the note with no
  "cannot be edited" said, an answered review takes the line away. The
  last-but-two and last-but-one fail with the refresh and the tap
  exclusion left out.
- **Predicted height equals drawn height with the mark (ADR-0031 §5).**
  `note_card_metrics_test.dart`: 7 new cases (each mark alone, beside
  three and five labels, beside the play icon with and without labels,
  coloured with pictures) at 2 widths × 3 text scales, exact. Leaving
  the chip out of the prediction fails all 7 at 162 px.
- **The core answers the mark; no shell works it out.** `Card` and
  `Note` carry it (`messages.rs`); the shell reads `card.copyNotice` and
  `note.copyNotice` only. `a_card_crosses_as_plain_data_and_carries_no_body`
  pins `copyNotice` on the wire, null on an ordinary note; every card
  and note in the golden-path walks carries `"copyNotice": null`.
- **Frames of the mark, light and dark, list and editor.** Under
  `<store>/tasks/F124-show-a-copy-is-a-copy/artifacts-1bf6febe/`:
  `list-light.png`, `list-dark.png` (the chip beside the rejected line
  under the title: a copy above its note, an ordinary note, a coloured
  copy and its coloured note, a copy with three labels and a play
  icon), `editor-light.png`, `editor-dark.png` (a horizon copy with its
  note, a deleted-elsewhere copy on a colour, a trashed copy), and
  `F124-frames_test.dart` that drew them.

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs: Card.copy_notice,
  CardCopyNotice, Note.copy_notice, CopyNotice
core/crates/keepclone-core/src/application/cards.rs: KeptCopies,
  kept_copies, card_of takes them
core/crates/keepclone-core/src/application/rows.rs: kept_copies and
  copy_notice_of, the ledger's two new readers
core/crates/keepclone-core/src/application/views.rs: Current.copies
core/crates/keepclone-core/src/application.rs: Reading and Drawing carry
  the marks, serves compares them, project returns Current,
  AcknowledgeNotice in notes_written, the new names exported
core/crates/keepclone-core/src/application/editor.rs: read_note reads
  copy_notice; note_of takes a Read
core/crates/keepclone-core/tests/application_copy_marks.rs: 14 tests
core/crates/keepclone-core/tests/application.rs, application_copies.rs:
  the field list; content() leaves the notice out
core/crates/keepclone-core/fixtures/golden-path/*.json: copyNotice null
  on every Card and Note reply
core/bindings/flutter/src/frb_generated.rs, third_party stub,
mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/notes/list/widgets/note_card.dart: copyNoticeWords, _CopyChip
  leading _LabelStrip
mobile/lib/notes/list/layout/note_card_metrics.dart: the strip measured
  from its boxes in order, the chip first
mobile/lib/notes/editor/widgets/copy_notice_line.dart: the words and the
  line
mobile/lib/notes/editor/open_note_editor.dart: copyNotice getter
mobile/lib/notes/editor/note_editor_screen.dart: the line, _openTheNote,
  the lock's Listener lets the line's taps through
mobile/test/notes/editor/note_editor_copy_notice_test.dart: 8 tests
mobile/test/notes/list/notes_list_copy_mark_test.dart: 4 tests
mobile/test/notes/list/note_card_metrics_test.dart: 7 cases (42 runs)
mobile/test/notes/editor/note_fixture.dart, test/support/golden_path.dart:
  copyNotice
docs: below
```

## Tests

All on the rebased tip `9436ff80`:

```yaml
cd core && cargo fmt --check:                     clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:             1772 passed, 0 failed,
                                                  58 ignored (live)
regeneration: md5 of frb_generated.rs and lib/src/rust/** identical
  before and after a regeneration on the rebased tree (0 lines moved);
  the name-collision grep reports only Account, Enrolment, Storage,
  SecureStore
cd core && cargo build -p keepclone-flutter:      built
cd mobile/packages/keepclone_core && fvm flutter test: 19 passed
  … fvm flutter analyze: no issues; fvm dart format .: 0 changed
cd mobile && fvm dart format .:                   0 changed
cd mobile && fvm flutter analyze:                 no issues
cd mobile && fvm flutter test:                    2135 passed
cairn arch check:                                 no findings
not run: the wasm build (bindings.md names no row a message change
  needs; messages.rs compiles there as plain serde), nothing on a device
```

## Documentation

- `core/doc/architecture/application-api.md`: the card's `copy_notice`
  and why it follows the notice; the projection's reading and `serves`;
  `Note.copy_notice`; the notices section; `NoteChanged` for
  `AcknowledgeNotice`.
- `mobile/doc/architecture/notes-list.md`: "A kept copy's chip leads the
  label strip"; the metric's walk.
- `mobile/doc/architecture/editor.md`: "A kept copy says so under its
  title, and opens its note".
- `mobile/doc/architecture/sync.md`: the marks end with the notice, *Not
  now* leaves them.
- ADR-0027 `built_note`: the Android shell marks both cards and the
  copy's editor (F124). No decision text touched.

## Follow-up

- The description's two sentences that marked only the copy were
  brought in line with V3 by the lead (40-log.md, 2026-10-09).
- The look waits on the maintainer's pick from the frames (V4's chip, or
  the line under the title drawn beside it). A veto is a follow-up task.
  The reviewer's reading of the frames: in dark, the chip looks muddy on
  the dark red and teal cards but stays legible. Open to veto.

## Noticed

- `fake_core_client.dart` is stateless, so the plan's "the fake answers
  from its notices" is the new list test's own core, not the shared fake.
- From the review, harmless: when sync from another device deletes the
  original for good while the copy's editor is open, the copy hears no
  `NoteChanged`, so "Open the note" stays until the copy reads itself
  again on return; tapping it opens an editor that closes on the gone
  note.
