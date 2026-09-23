# Result — T056

## Commit

Branch `review/T056`, one commit
`314f82c (14542ff rebased onto 19db648, no conflict)` on b35575d (the executor's
baa4cde, rebased and reviewed; see the review in `40-log.md`):

```text
doc(adr): say that deleting a note takes nothing from its copies

A horizon copy is made from the device's whole document of the note,
history and all, under a record of its own, and every picture both
notes show is sealed again for it. So a delete forever of the original
takes nothing from the copy. ADR-0027's r4 ("history is referenced,
never copied") still described the snapshot client, and the mobile
Delete-forever comment read as if the core could not count what a
delete takes, rather than there being nothing to count.

ADR-0027 gains a revision that removes r4 and says why; ADR-0040's
relation to it says the same. A trap in the core's sync page binds the
fork and the Delete-forever dialog, and two core tests pin it: the
copy keeps its text and version on every device after the purge, and
a picture it shared with the original still opens after the
original's picture deletes have gone out.

Closes T056
```

## Summary

What a delete forever takes from a copy is nothing, by construction:
the copy is the device's own document under a new id, its pictures are
sealed again, and `forked_from` is a mark nothing load-bearing reads.
The answer is written where a reader of the fork, the purge or the
dialog looks, and two tests fail the day it stops being true. No count,
no query, no message, no shell change beyond comments.

## Changes

```yaml
core/crates/keepclone-sync/tests/notes.rs:
  a_note_deleted_for_good_takes_nothing_from_the_copy_that_forked_off_it
core/crates/keepclone-sync/tests/attachments.rs:
  a_picture_the_copy_shared_with_its_original_survives_the_originals_purge;
  the Stale fixture carries the account and the phone
core/doc/architecture/sync.md:
  trap "A note deleted for good takes nothing from its copy", bound to
  fork.rs and confirm_delete_forever.dart
doc/architecture/sync-loop.md:
  fork step 1 "history and all"; the copy is an independent note, linked
  to the trap
doc/adr/0027-fork-detection-and-resolution.md:
  r4 removed; revision 2026-09-23; revised: gains the date
doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:
  Relations sentence on ADR-0027 extended
mobile/lib/notes/list/widgets/confirm_delete_forever.dart: comment
mobile/doc/architecture/notes-list.md: the sentence under the trash
mobile/lib/sync/copy_review_screen.dart: comment, no "shared history"
mobile/doc/architecture/sync.md: the same sentence
```

## Tests

```yaml
core:   cargo fmt --check clean; clippy --all-targets -D warnings clean;
        cargo test 991 passed, 0 failed, 39 ignored (baseline 989);
        on b35575d after review: 999 passed, 0 failed, 39 ignored
mutations: both fail their test, see 40-log.md; reverted; repeated
        by the reviewer
mobile: dart format 0 changed; flutter analyze no issues;
        flutter test all 1168 passed; after review on b35575d, 1179
checks: grep "counts no fork descendants" mobile/ -> nothing;
        ADR-0027 names T056; cairn context on the dialog lists the trap;
        cairn adr check no findings; cairn arch check 10 "unused"
        notices, all on core slice meta.yml, none from this change
```

## Documentation

Updated as above. Left alone: ADR-0027 §4's prose and its 2026-08-23
revision (the new revision carries the change), the dated design notes,
`frontend/` (read-only reference).

## Follow-up

- T067 (warn before Delete forever) is cancelled by this decision:
  there is nothing to warn about. Its status is the lead's to change.
- F127's description cites ADR-0027 r4 as standing; r4 is removed.
- The tombstone that drops an owed edit is `B088`; the plan's
  Boundaries now name it.
