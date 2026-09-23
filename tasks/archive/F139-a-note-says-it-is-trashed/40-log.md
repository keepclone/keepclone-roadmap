# Log — F139

## Baseline (d2fa348, before the first edit)

```yaml
core:   cargo fmt --check clean; clippy -D warnings clean; cargo test all green
mobile: flutter analyze no issues; flutter test 1123 passed
greps:  trashed_at 0; fixture trashed 0; stale claims 4 hits (the fifth is
        worded "`Note` carries no\n`trashed` field" across a line break, so
        the regex misses it); picture_count 0; Vec<String> 1
```

The first baseline `cargo test` compiled after the first edit had landed
mid-run; it was redone on a detached d2fa348 with the edits parked in a
WIP commit, which is the run above.

## Plan facts corrected

- `test/notes/list/trash_screen_test.dart` is `trash_view_test.dart`
  (literals at :180 and :212); `mobile/doc/architecture/editor.md`'s
  claim is at :569, not :546.
- The fixture key is `"trashedAt"` (serde camelCase, and the lead's V1
  flip to `trashed_at`), so the gate's `grep -c '"trashed"'` reads 0 by
  construction; the line that answers the claim is
  `grep -c '"trashedAt"' fixtures/golden-path.json` → 1.
- The lead's brief asked for a stub per new struct; the stubs file and
  `tests/vocabulary_stubs.rs` are per enum only (no struct has one, e.g.
  `CarriedLabel`), so `NoteWithPicturesTooLarge` needs none and has none.
- The account query returns an account-side `RefusedPictures { note_id,
  count: usize }` (it cannot name the application's message type);
  status.rs maps it with `count()`. Not exported beyond `account`: status
  never names it.

## Load-bearing tests, each seen red

| test | mutation | red output |
| --- | --- | --- |
| application_editor `a_trashed_note_opened_answers_when_it_was_trashed` | `trashed_at: None` in `note_of` | left None, right Some(1700000000) |
| application_editor `a_restored_note_answers_that_it_is_not_in_the_trash` | `trashed_at: Some(0)` in `note_of` | left Some(0), right None |
| application_editor `a_note_trashed_elsewhere_while_open_moves_and_says_it_is_trashed`, the read | `trashed_at: None` in `note_of` | left None, right Some(1700000000) — the event assertion before it passed |
| same, the event | `self.changed_open_notes.insert(id)` under `imported.applied` in `refresh_open_notes` replaced by `let _ = id;` | left [], right [(id, Remote)] |
| golden_path `the_golden_path_is_what_a_real_session_answers` | fixture without `"trashedAt"` | step 7 claims … the core answered `"trashedAt": null` |
| application_sync `the_too_large_list_counts_live_pictures_and_leaves_the_trash_out` | status mapping the old id list with `picture_count: 1` (no filter, no count) | two entries, count 1 each |
| same | `picture_count: 1` always | count 1 vs 2 |
| same | trashed filter made `is_trashed(..) \|\| true` | the trashed note listed |
| application_sync `a_picture_refused_as_too_large_reads_too_large_and_leaves_health_alone` (:688, `before…is_empty()`) | the probe's early return answering every note with count 0 | panicked at :688 |
| application_editor `an_edit_after_the_trash_leaves_the_stamp_at_the_trash` (review) | `standing.trashed_at.and(note.updated_at)` in `note_of` | left Some(1700000060), right Some(1700000000); the other four trash tests stayed green |
| application_editor `a_note_trashed_again_answers_the_second_trash` (review) | `trash` in application/notes.rs stamping `MetaValue::Integer(1_700_000_000)` (the test clock's start, so every first-trash test stays green) | left Some(1700000000), right Some(1700000060); the only one red |
| application_sync `the_too_large_count_leaves_a_delivered_picture_out` (review; limit 1000 bytes, a 9-byte picture stored, a 2008-byte one refused) | `count: listing.note.attachments.len()` in `refused_in` | count 2 vs 1; the other two too-large tests stayed green |

The remote-trash event was green at once, as the plan allowed:
`refresh_open_notes` needed no change.

## Generator

Two runs; the collision perl line printed nothing; `git status
--porcelain` was identical before and after the second run. The diff
moved only `trashedAt` on `Note` and the `NoteWithPicturesTooLarge`
list on `Status` (frb_generated.rs, frb_generated{,.io,.web}.dart,
third_party/…/messages.dart). The first run installed the Flutter
version through fvm (minutes).

## Rebases

Rebased from d2fa348 onto c79ead4 (B090) before the first review, and
onto eade356 (F137) after it; neither had conflicts, since B090 touched
account.rs's `refresh_after`, labels.rs, notes.rs and the sync crate,
and F137 only Dart files this change does not touch. Generator twice
after each: no collision, tree clean.

## Review: fix first

The review found the code right and asked for three things, closed in
the same single commit:
- pin the stamp's value, not its presence — the two editor tests above;
- pin that the count counts refused pictures only — the sync test above;
- `notes_waiting_for_room`'s doc comment had landed on the new
  `notes_with_pictures_too_large` in status.rs; it is back on its own
  function and the new one has its own.

Gate on eade356: fmt, clippy clean; cargo test 75 binaries ok, 983
passed; mobile format 0 changed, analyze clean, 1131 passed; bindings
package analyze clean.

## Guard

The isolation guard refused python heredoc edits on the worktree, a
`sed` on a path in a shell variable, `git -C ../../..` and `cd core &&
cargo fmt && cd ..`; edits went through the Edit tool and single-path
`sed`.

## Fresh review at 0d53886 (2026-09-23, recorded by the lead at handover)

Verdict: fix first, tests and one doc comment; the code is right as
derived. The round the next lead sends to the executor (resume it by
message; its worktree holds the branch), then rebase onto main by sha
and accept:

1. Pin the value of `trashed_at`, not its presence: trash, advance the
   clock, edit, read `== Some(stamp)`; and trash, restore, advance,
   trash again reads the second stamp. Mutations that must go red:
   `standing.trashed_at.and(note.updated_at)` in `note_of`; `trash`
   stamping a constant.
2. Pin that the count counts refused pictures only: one note with a
   small delivered picture and a large refused one reads count 1.
   Mutation: count `attachments.len()` whenever any is refused.
3. status.rs:156-158: the doc comment for `notes_waiting_for_room`
   now sits on `notes_with_pictures_too_large`; move it back and give
   the new function its own.

Consumer plans: F135's description :16 and :75-76 still describe the
old id list as context; F140's doc line numbers are stale (editor.md
:569, notes-list.md :598, slices/editor.md :39); F141's "Deleted N
ago" rests on item 1.
