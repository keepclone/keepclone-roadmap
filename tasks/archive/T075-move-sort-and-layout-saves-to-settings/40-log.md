- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V5 are the lead's defaults, not reviewed. Mobile only, no device, no target; shares no file with the work in flight.

## Execution

- Lead's decisions, taken as given: V1 to V5 stand as written. All five
  settings commands move to a new `CoreSettings` in
  `mobile/lib/core/core_settings.dart`; callers change one import line;
  members keep names, signatures, order and doc comments; the sort's
  refusal test sits in `notes_list_screen_test.dart` beside the
  layout's, with a refusal flag on that file's `_Account`; the sentence
  is pinned as it reads today. No message, binding, core or migration
  change; nothing on screen changes; no file F153 touches.
- Lead's overrides of the skill: branch cut from main's hash 0166a47b
  (detached, then `git switch -c`); no `roady task` status command run
  (the lead ran `ready` and `start`, and does `review`); commits made on
  the task branch with the lead's permission; log and result left
  uncommitted in the store.
- Assumptions, checked at 0166a47b before the first edit:
  - the five are the last five members of `CoreSync` (:138-161), and no
    other file in `lib/core/` declares those names: held (grep over
    `mobile/lib/core` finds them in `core_sync.dart` only).
  - called as methods only from the five `lib/` files; `test/` and
    `tool/measure/` only name their `Command`s: held (grep for the five
    call forms).
  - none of the five callers uses another `CoreSync` member: held;
    analyze is clean with `core_sync.dart` dropped from all five.
  - no `core_settings.dart`, no `CoreSettings`: held.
  - only `mobile/doc/architecture.md` and `mobile/doc/slices/core/core.md`
    list the seam's files: held. `mobile/doc/architecture/editor.md`
    names `core_editor.dart` only as a trap path, not a file list.
- S2 is shown by re-opening the sort sheet and reading which row carries
  the arrow (the sheet draws it on the sort in force only). The test
  starts from `Last edited`, newest first, so the arrow has a tooltip to
  find; `Manual` carries none.
- Mutations of `_chooseSort`, each run alone and reverted (output in the
  scratchpad, `T075-mutation-s{1,2,3}.txt`):
  - S1: the `_say` line removed from the `catch` -> fails at the
    sentence (`Found 0 widgets with text "The sort could not be
    changed. Try again."`).
  - S2: `_sort = chosen;` moved before the `try` -> the sentence and the
    view checks pass; fails at `find.byTooltip('Sort oldest first')`
    (found 0).
  - S3: `await _view.showAnother(sort: _sort, ...)` added in the
    `catch` before `return` -> fails at the `CloseView` check
    (`Command.closeView(viewId: view-1)` sent).
- Commits: the lead asked for type `refactor`. The move commit
  (`39239579`, `Closes T075`) is `refactor(mobile)`; the test-only commit
  (`47b4f5ec`) is typed `test(mobile)`, since it changes no code. Branch
  tip `47b4f5ec`.

## Review

- 2026-10-09 reviewer, fresh context, own worktree detached at
  `47b4f5ec`, base `0166a47b`. Exit: accept. No findings.
- The move: `core_sync.dart` lines 137-161 at the base, diffed against
  `core_settings.dart` lines 11-34, differ only in the blank line before
  the first member. Names, signatures, order and doc comments kept. The
  five callers each change one import line and nothing else.
  `core_sync.dart` header unchanged. The files still importing
  `core_sync.dart` are all under `lib/sync/`, `test/sync/` and
  `notes_list_under_sync_test.dart`.
- The test: `refusingSort` on `_Account`, the refusal arm placed before
  the catch-all. The sentence is unchanged. S2's arrow check is sound:
  the sheet draws an arrow only on the row in force, and its tooltip is
  "Sort oldest first" for Last edited newest first and "Sort Z to A" for
  Title A to Z (`sort_order_sheet.dart:155-175`).
- Mutations of `_chooseSort`, each run alone on the new test and
  reverted (`git status` clean after each; outputs in the scratchpad as
  `T075-review-mutation-s{1,2,3}.txt`):
  - `_say` removed: fails, found 0 widgets with the sentence.
  - `_sort = chosen` before the `try`: fails at test line 503,
    `find.byTooltip('Sort oldest first')` found 0.
  - `_view.showAnother(...)` added in the `catch`: fails at line 498,
    `Command.closeView(viewId: view-1)` sent.
- Boundaries: no file under `core/`, `packages/`, `backend/`; none of
  `sync_screen.dart`, `core_editor.dart`, `fake_core_client.dart`;
  docs changed are `mobile/doc/architecture.md` and
  `mobile/doc/slices/core/core.md` only, and no other page names
  `CoreSync`, `core_sync` or a moved member. Added lines all under 80;
  no history narration.
- Gate: `fvm dart format .` 222 files, 0 changed; `fvm flutter analyze`
  no issues; `fvm flutter test` +1877, all passed; `cairn arch check`
  and `cairn adr check` no findings. The core slice owns
  `mobile/lib/core/**` and every feature slice reaches it by that glob,
  so no new port.
- 2026-10-09 lead: review round 1, exit accept, 0 findings, no signal; the reviewer ran every probe. Tip 47b4f5ec on 0166a47b (current main); the executor and the reviewer each ran the Flutter gate (1877 passed).
