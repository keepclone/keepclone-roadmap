# Log

## Preparation

- The filed criteria had `Card` and `Note` read `forked_from` and
  `copy_cause` from the copy's document. Dropped. ADR-0027's 2026-09-24
  revision, written two days after this task was filed, makes the
  notice the marking and has every review outcome end it. The document
  marks are permanent and synced, so a mark built on them would stay
  after *Keep both*.
- The old client (`frontend/`) marked both notes' cards and the copy's
  editor while the copy waited for review (`_CopyMarker`, `_CopyStrip`).
  That is what makes the editor's way to the original the missing half
  of the review, not a new ability.
- A notice ending writes no note, so an open view would not re-answer
  the copy's card on its own (`Reading::serves`). Named in the plan as a
  claim, since it is the one way the mark goes stale.

- 2026-10-09 lead: readied. V1 to V10 are the lead's decisions, open to veto, with one override: V3 now marks both cards (the preparer proposed the copy's only), because the old client marked both and an old client feature is never dropped; the look is negotiable and the frames show it for the maintainer's veto. V8's card field widens from a bool to a two-variant value to carry that. Messages change, so it runs in a core slot after T043 lands and regenerates the binding.

## Execution

Branch `feat/F124-show-a-copy-is-a-copy`, cut from main at `295fee67`,
tip `1bf6febe`. The lead ran `roady task start`, owns `roady task
review` and the store commit, and gave permission to commit the code.

Assumptions from the plan, checked against the tree:

- `Card` built only in `cards.rs::card_of`, `Note` only in
  `editor.rs::note_of`: held (grep of `Card {` / `Note {` in `src/`).
- The ledger read only through `Account::fork_notices`: held; every read
  is in `rows.rs`, and the two new readers are there too.
- `NoteCard` built only in `masonry_section.dart` (twice) and
  `trash_view.dart`: held. The trash sizes through `NoteCardMetrics`
  too, so the chip needs nothing there.
- The copy review builds no `NoteCard`: held (Material `Card` only).
- `T043` lands before the binding: held; it is archived and on main
  (`f3c63e77`), so the branch cut from `295fee67` carries it.
- "The fake core answers `copy_notice` from the notices it holds":
  broken. `mobile/test/support/fake_core_client.dart` holds no state; each
  test hands it an answering function. The new list test's own core
  answers each card's mark from its notices, which is the claim the plan
  wanted; the shared fake is unchanged.

What the plan did not name:

- `core/crates/keepclone-core/fixtures/golden-path.json` and
  `mobile/test/support/golden_path.dart`: the card and the note gained a
  field, so the fixture's step 7 and step 8 gained `"copyNotice": null`,
  and the Dart reader decodes it.
- `core/bindings/flutter/src/third_party/.../messages.rs`: a stub for the
  new enum `CardCopyNotice` (bindings.md, "A third-party enum with data
  is opaque unless an override says not").
- `tests/application.rs`'s card field list and
  `tests/application_copies.rs`'s `content()` (the notice is not
  content).
- `AcknowledgeNotice` now raises `NoteChanged` for the copy where an
  editor holds it open. It writes no note, but the copy's `Note` loses
  `copy_notice`, and without the event an open copy kept its line.
- The copy's editor reads itself again (`refresh`) on return from the
  note it opened: a delete forever done there moves the line's button
  and raises nothing the copy's editor hears.
- A locked editor's `Listener` says why the note takes no edit on any
  tap off the collage; the copy's line is kept from it as the collage
  is, so `Open the note` works on a trashed copy (V9).

Choices inside the plan:

- V8: `CopyNotice.note_id` is set by whether this device holds the note
  (`note_meta` answers, trash included), for both causes; a
  `DeletedElsewhere` copy's note is never held, so it is always `None`.
- V3/V8: a note that is both a copy and another notice's note is
  `KeptCopy`.
- V4 "first in the strip": the chip goes before the play icon. Nothing
  else about the icon moved.
- The card's words: "Kept copy" and "Has a kept copy". The editor's are
  V10's.
- The editor's line is held at a button's height with or without the
  button, so the body sits as far below it for both causes (seen in the
  first draft of the frames).

The ViewChanged claim's test was mutated: without the copy marks in
`Reading::serves`, `an_acknowledgement_redraws_both_cards_of_an_open_view_unmarked`
and `keeping_the_note_unmarks_both_and_restoring_the_copy_does_not_mark_it`
fail. The card metric with the chip left out fails 7 cases at every
width and scale; the editor's refresh and tap exclusion left out fail
their two tests; the chip not drawn fails two list tests.

Frames: `<store>/tasks/F124-show-a-copy-is-a-copy/artifacts-1bf6febe/`,
drawn by `F124-frames_test.dart` beside them (run from `mobile/test/`,
then removed; system Roboto from the Flutter cache, no font kept).

- 2026-10-09 lead: the description's two sentences saying only the copy is marked were older than the V3 override and are corrected to both cards; the executor built both, as briefed.

## Rebase onto b2bd3f89 (T047)

- 2026-10-10, lead's order: rebased `1bf6febe` onto `b2bd3f89`; tip now
  `d6f3cb87`, the one commit amended. Git reported no conflict: rename
  detection carried the old fixture's two `copyNotice` lines into
  `fixtures/golden-path/typing.json`, and the Dart decoder merged
  cleanly. The replay then failed on 11 steps across the walks; every
  Card and Note reply in `checklist`, `labels`, `pictures`, `sync`,
  `trash` and `typing` gained `"copyNotice": null`. Regenerating changed
  0 generated files. The frames keep `artifacts-1bf6febe/`: same change.

- 2026-10-10 lead: review round 1 at d6f3cb87, exit accept with 1 small finding (no test pins that a note which is both a copy and another notice's original gets KeptCopy, cards.rs:52) and 1 harmless note (a delete-forever of the original from another device while the copy's editor is open leaves "Open the note" until the copy re-reads), no RFC; the reviewer ran every probe itself and wrote nothing in the store. The lead sends it back for one round: the test is small, in code the task touches and inside its Boundaries. The reviewer's frame reading (the dark chip looks muddy on dark red and teal cards, legible) is for the maintainer's veto, in the result.

## Review round 1

- Rebased `d6f3cb87` onto `ea74b9fa` (T057): no conflict, the editor
  files merged cleanly. Tip now `9436ff80`, the one commit amended.
- The finding: added
  `a_copy_that_another_copy_was_made_from_is_marked_as_a_kept_copy` to
  `tests/application_copy_marks.rs`. It forks the copy a second time
  through the horizon, so the copy is one notice's copy and the other's
  note, and asserts its card is `KeptCopy`, the first note's
  `HasKeptCopy` and the second copy's `KeptCopy`. With `kept_copies`
  writing the copies first and the notes over them it fails (left
  `HasKeptCopy`, right `KeptCopy`), alone among the file's 14; reverted.
- The harmless note is under "Noticed" in the result, and the frame
  reading under "Follow-up", beside the maintainer's pick.
- Checks on `9436ff80`: core 1772 passed, 0 failed, 58 ignored; shell
  2135 passed; package 19; fmt, clippy, analyze, format and `cairn arch
  check` clean; regenerating changed 0 generated files.

- 2026-10-10 lead: review round 2 at 9436ff80 (rebased onto ea74b9fa over T057, no conflict; one new test), exit accept, 0 findings, no RFC; the reviewer ran every probe itself and wrote nothing in the store. Reviewed in slot agent2 detached at the tip. Accepted at 9436ff80. For the maintainer at the accept: the frames under artifacts-1bf6febe/ (list and editor, light and dark), the V3 override (both cards marked), and the dark chip's look on dark red and teal cards, all open to veto.
