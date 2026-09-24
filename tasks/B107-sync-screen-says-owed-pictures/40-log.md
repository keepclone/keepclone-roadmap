# Log: B107

## Start

Branch `fix/B107-sync-screen-says-owed-pictures`, cut from `main` at
`468176d` (the plan was written at `e6a87a6`). The lead took V1-V8 as
they stand.

## Seams since `e6a87a6`

Re-read at `468176d` every file the plan names. Nothing in the plan's
content changes.

- `application/messages.rs`: `Status` is at ~1153 (the plan says
  ~1118); F147/B088 added vocabulary above it. Its fields are as the
  plan read them.
- `account/attachments.rs` (`notes_with_refused_attachments` ~246),
  `account/notes.rs` (`notes()` ~272), `application/status.rs`
  (`status_over`): unchanged since `e6a87a6`.
- `mobile/lib/sync/sync_presence.dart`: F127 added `keepCopyContent`
  at its end. Nothing this task reads.
- `mobile/doc/architecture/sync.md`: F127 grew "The copy the core
  kept", and the surfaces tree now shows `CopyNoticeBanner →
  CopyReviewScreen`. The sections this task touches ("What the core
  answers", the surfaces tree, "A list the core will not give…", "A
  picture refused as too large…") are where the plan expects them.
- `sync_screen.dart`, `sync_words.dart`, `set_aside_card.dart`,
  `status_fixture.dart`, `sync_screen_test.dart`: unchanged since
  `e6a87a6`.
- **The last gate line is not empty at the base.** `git diff --stat
  e6a87a6 -- … core/crates/keepclone-sync …` already lists six
  `keepclone-sync` files (B088's `apply.rs`, `engine.rs`, `fork.rs`,
  `lib.rs`, two test files). The line asks that this task leaves ADR-0032,
  the sync crate and `frontend/` alone, so it is judged against the
  base: `git diff --stat 468176d -- …` must be empty.

## Baseline (before the first edit)

```text
cargo fmt --check                          clean (exit 0)
cargo clippy --all-targets -- -D warnings  Finished, no warning
cargo test                                 every "test result: ok", no failure
flutter_rust_bridge_codegen generate       Done!; git status --porcelain empty
fvm dart format .                          Formatted 211 files (0 changed)
fvm flutter analyze                        No issues found!
fvm flutter test                           +1447: All tests passed!
cairn arch check                           10 findings (unused), all notices
grep -c "pub notes_with_pictures_owed…"    0
grep … application_sync.rs / application-api.md / mobile/lib/sync
                                           nothing
grep notesWithPicturesOwed sync_status_action.dart   nothing
```

(`fvm dart format .` first failed to resolve `flutter_lints`: a fresh
worktree has no `.dart_tool`. `fvm flutter pub get` fixed it.)

## Phase 1, core: the red runs

The field went in filled with `Vec::new()`, and
`notes_with_owed_attachments` went in as a walk with no probe, so both
halves of the claim could be seen failing.

```text
cargo test -p keepclone-core --no-fail-fast --test application_sync --test attachments owed
test a_note_holding_only_a_picture_refused_as_too_large_is_not_owed ... FAILED
test a_picture_removed_before_going_up_takes_its_note_off_the_owed_list ... FAILED
test a_transfer_that_uploads_a_notes_only_owed_picture_takes_it_off ... FAILED
test a_trashed_note_with_an_owed_picture_stays_listed ... FAILED
test a_note_stays_listed_while_one_of_its_two_pictures_is_still_owed ... FAILED
test a_note_joins_the_owed_list_when_a_picture_is_attached_to_it ... FAILED
test a_second_note_joining_the_owed_list_raises_one_status_change_and_no_axis ... FAILED
test a_transfer_on_a_full_account_leaves_the_owed_list_as_it_was ... FAILED
test result: FAILED. 4 passed; 8 failed; …
test with_no_picture_owed_the_owed_notes_are_answered_without_reading_a_note ... FAILED
  called `Result::unwrap()` on an `Err` value: Record("a local record
  could not be read or exported: the bytes are neither a delta nor a
  checkpoint of a note")
```

After the probe (`owes_uploads`) and the field filled in `status_over`:
`test result: ok. 12 passed` and `ok. 2 passed` on the same filter.
Two tests were renamed afterwards to keep `cargo fmt` on one line
(`…_is_one_status_change_and_no_axis`, `…_answered_reading_no_note`).

- **The two negative claims were given a positive first step** (the note
  is listed before its picture is refused, or removed), so they fail
  against an empty list rather than passing on it.
- **"Decodes no note" is pinned at the account, not the application**
  (`tests/attachments.rs`, one more file than the plan lists). Through
  the application the claim cannot be isolated: the status also runs
  `blobs::not_on_device`, which decodes every closed note whatever is
  owed, so a note made unreadable fails the status either way. The test
  closes a note, overwrites its row's document with bytes no decode
  reads (a second connection to the database file), and asks
  `Account::notes_with_owed_attachments` with nothing owed: the walk
  fails on it, the probe does not.

## Phase 1: the regeneration

First run moved exactly three generated files, and only `Status`:
`frb_generated.rs` (+6), `frb_generated.dart` (22 lines, the field's
read and write), `messages.dart` (+17: the field, its doc, the
constructor, `hashCode`, `==`). The second run moved nothing: `git
status --porcelain core/bindings/flutter mobile/packages | grep -v '^??'
| wc -l` gave 3 after each, the same diff stat. The collision line
printed nothing. `aStatus` gained `notesWithPicturesOwed` (default
empty); `fvm flutter analyze` was clean with no `lib/` change.

(The `git -C ../../..` half of the gate line is refused in an isolated
worktree; the same `git status` was run from the worktree root.)

## Phase 2, shell: the red runs

`pictureOwedSentenceFor` went in returning `''` and `outboundImpact`
returning `String?` with its old mapping, and `_Summary` learned to
leave a null out, so the files compiled and the tests could fail:

```text
fvm flutter test test/sync/sync_words_test.dart test/sync/sync_screen_test.dart
… nothing is said to be waiting while a picture is still owed … [E]
  Expected: null   Actual: 'Nothing is waiting to go out.'
… a note with a picture owed says what its tile says … [E]
  Expected: 'Not uploaded yet.'   Actual: an empty string
… each is named by its id head, says it is not uploaded yet … [E]
  Found 0 widgets with text "Pictures waiting to go out"
… on a full account the card says it waits for room [E]
  Found 0 widgets with text "Not uploaded yet, waiting for room."
… the section sits between the summary and what is set aside [E]
… Open note opens the editor on that card's note … [E]
… a status that no longer names a note takes its card away [E]
  Found 0 widgets with text "Note · note-2"
… the headline is the same with and without them [E]
  Found 0 widgets with text "Pictures waiting to go out"
… no number of pictures is said [E]
  Found 0 widgets with text "Note · note-3"
+40 -9: Some tests failed.
```

Two new tests were green before the change, by construction: "queued
rows are counted whether or not a picture is owed" (V6's third case,
unchanged behaviour) and "with none, there is no such section" (an
absence the base already had). The headline and no-number tests were
given a positive first assertion (the section is drawn) so they fail on
the base rather than passing on an empty screen.

## Shell choices inside the plan

- The card look is shared, not copied: `_RowCard` moved out of
  `set_aside_card.dart` into `widgets/row_card.dart` as `RowCard`, with
  `OpenNoteButton` beside it (the push `PicturesTooLargeCard._open` did,
  now used by both cards). `PicturesTooLargeCard`'s behaviour is
  unchanged; its tests pass as they were.
- The section headings are slivers of the screen (`_HeadingSliver`),
  so "What is set aside" left `_Summary` and the new heading sits
  between them; `PicturesOwedSection` is the card list alone.
- `_Summary`'s impact lines each carry their own gap now, so a null
  outbound line leaves no empty gap.
- `mobile/doc/slices/sync/meta.yml`: one sentence in the editor edge's
  `why`, since the new card uses the same edge. No new edge.

## Done gate (at `df94f9b`)

```text
cargo fmt --check                          fmt=0
cargo clippy --all-targets -- -D warnings  Finished `dev` profile …, no warning
cargo test                                 78 "test result: ok" lines, no
                                           FAILED / panicked line
codegen, first run                         3 generated files, Status only
codegen, second run                        still 3, same diff stat
collision line                             printed nothing
fvm dart format .                          Formatted 213 files (0 changed)
fvm flutter analyze                        No issues found!
fvm flutter test                           +1458: All tests passed! (base 1447)
cairn arch check                           10 findings (unused), as at base
grep -c "pub notes_with_pictures_owed: Vec<String>" messages.rs   1
grep notes_with_pictures_owed application_sync.rs   784, 853, 941
grep notes_with_pictures_owed application-api.md    915 (counts), 994
grep "Pictures waiting to go out" mobile/lib/sync   sync_words.dart:81
grep notesWithPicturesOwed sync_status_action.dart  nothing
git diff --stat 468176d -- ADR-0032 keepclone-sync frontend   empty
git diff --stat e6a87a6 -- (same)          6 files, 651+/47-, as at base
```

The pre-commit hook ran `cairn arch check` and passed with the same
10 notices.

## Frames

The emulator walk was not made: reading the emulator lock file in the
shared scratchpad was refused by the session's permission classifier,
so the lock protocol could not be followed and the emulator was left
alone. The frames are the widget-test rendering instead: a throwaway
test (deleted, never committed) pumped `SyncScreen` over the fake core
at 1080x2400, 2.625 dpr, with the real `AppTheme` and Roboto loaded
from the Flutter SDK's material fonts, and wrote PNGs to
`{keepclone}/screenshots/B107-df94f9b`:
`01-offline-two-notes.png`, `02-account-full-two-notes.png`,
`03-offline-two-notes-dark.png`.
