# Log — T020

## 2026-08-16 — agent — execution started

Branch `refactor/T020-what-the-trash-card-renders`, cut from local `main`
(`a572b31`).

**Dependency verified.** `F053` is `done`, and everything it built is where
the plan says: `documents.preview` is written by `DocumentRepository.store`,
`_withLabelsAndPreview` and `_groupByListItem` sit beside `watchTrash` in
`note_repository.dart`, and `NoteListItem` is the value they produce. Nothing
in the plan needed correcting before starting.

**Call sites confirmed before touching the type.** `watchTrash` has one
production caller (`TrashCubit`) and, in tests, `note_service_test.dart:111`
plus the `trashed()` helper at `:546`, and three in
`live_backend_sync_test.dart` (`:324`, `:380`, `:424`). The four `.isEmpty()`
assertions need nothing, as the plan predicted.

Next: work the checklist bottom up — query, service, state, cubit, screen,
card — letting the analyzer name each caller in turn.

## 2026-08-16 — agent — implemented, tests green

The checklist ran as written; nothing in the plan needed revising. Three
things are worth recording.

**The VM tests went beside the preview tests, not the trash ones.** The plan
said "beside the existing trash tests" (`note_service_test.dart:104`), but the
`documentSaying` helper both new tests need is declared at `:338`, below them.
A Dart local function cannot be referenced above its declaration, so the two
tests sit after `a note from another device arrives with its preview` instead
— which is where the other three preview-join tests are, and reads better for
it. No coverage moved.

**The widget test's comment was corrected before it landed.** The plan calls
it the regression for the `FutureBuilder` being gone, "the text is there on
the first frame". It is not, and cannot be: the cubit's stream emits after the
first frame, so on frame one the screen is still showing "Nothing in Trash".
`pumpAndSettle` is required, and the comment now says what the test actually
proves — the text arrives with the item, not from a read the card started.
What guards the `FutureBuilder` is the prompt's grep, which returns nothing.

**Two documentation edits beyond the plan's four.** `editor.md` gained a
sentence where it already explains `watchNote`'s `.distinct()`, because
`trash.md` now cites it for why that query joins labels and not `documents` —
the reasoning lived only in a code comment. And the `architecture.md` index
row for `trash.md` names the section that was added to it.

Verification: `fvm dart format .` (0 changed), `fvm flutter analyze` (no
issues), `fvm flutter test` — all green, 1036 tests, three of them new.

Next: `50-result.md`, then `review`.
