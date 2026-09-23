# Log — B068

## Baseline, before the first edit (branch cut at d9e5509)

```yaml
cd core && cargo fmt --check:                   clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test:                          74 suites, 866 passed, 0 failed
cd mobile && fvm flutter analyze:               No issues found
cd mobile && fvm flutter test:                  961 passed ("All tests passed!")
```

## Load-bearing tests, each seen red

Core, `core/crates/keepclone-core/tests/application.rs`:

```yaml
- test: a_note_restored_before_delete_forever_is_refused_and_kept
  red_against: today's delete_forever (no stamp read) — answered Done
  also_red_under: [inverted check (trashed_at.is_some()),
                   refusal answered Reply::Done,
                   tombstone then answer the refusal — note.unwrap() panicked]
- test: a_note_never_trashed_is_refused_and_no_view_is_told
  red_against: today's delete_forever — answered Done
  also_red_under: [refusal answered Reply::Done, inverted check]
  view_event_half: seen red alone by dropping the check (`&& false`)
    with the answer assertion removed for that run —
    "assertion failed: view_events(&events).is_empty()"
- test: deleting_a_note_for_good_leaves_nothing_for_a_later_pass_to_pull
  premise: rewritten — the note is trashed (TrashedAt set) before the
    pass that carries it to the phone; its "left" reads the Trash view,
    since a trashed note is never in the Notes view
  red_under: inverted check — answered Refused NoteNotInTrash
- test: deleting_forever_a_note_this_device_does_not_hold_is_refused
  red_against: today's delete_forever — answered Done, not NoSuchNote
```

`write_and_follow` raises no view event on a refusal whatever was
written, so a mutation that tombstones and still answers the refusal
does not turn the event assertion red; it turns the "the note stays"
half red instead. The event half is only reachable by a mutation that
answers `Done`, which the answer assertion catches first — hence the
separate run without it.

Mobile, `mobile/test/notes/list/trash_screen_test.dart` — the fake's
`DeleteForever` of a held, untrashed note answers `Refused
NoteNotInTrash` with no view event, as the core does; each test flips a
note's `trashed` without raising an event, so the screen's view still
holds it when the command goes:

```yaml
- test: "one card a note restored after the view was read is kept, and says so"
  red_under: the `core.Failure_NoteNotInTrash() => _restoredElsewhere`
    arm deleted (falls to `_`) — 0 widgets with the sentence
- test: "Empty trash a note restored after the ids were read stays, the
    rest go, and nothing is said"
  red_under: `_worthSaying` keeping every refusal (`key: value` without
    the `is! Failure_NoteNotInTrash` guard) — 1 SnackBar found
```

## Bindings

Regenerated once; the second run (the collision check) moved nothing
and printed nothing. The generated diff is `Failure`'s new variant and
the renumbering of every `Failure` tag after it (the variant sits
beside `NoteNotOpen`, mid-enum); no other type moved.

## Deviations

- The one-card sentence is the Acceptance Criteria's string exactly,
  "Restored on another device — not deleted", without the full stop
  the screen's other sentences carry.
- The command runner's isolation check refused `python3`/heredoc edits
  on `mobile/test` and a multi-line script into the scratchpad; those
  edits went through the editor instead. Not a plan change.

## Review round (fresh review: accept, one test gap, two untested claims)

```yaml
- test: "Empty trash a note restored meanwhile is not counted beside one
    gone elsewhere" (trash_screen_test.dart)
  red_under: the reviewer's mutation — trash_screen.dart:204 passes the
    unfiltered `outcome.refused` to `_sentenceForRefused`; 0 widgets
    with "1 note was no longer in the trash."
- test: a_note_trashed_again_after_a_restore_is_deleted_forever
  red_under: inverted check (`trashed_at.is_some()`)
- test: a_restore_pulled_from_another_device_is_refused_delete_forever
  fixture: the existing TwoDevices (support/two_devices.rs), as
    a_cleared_register_reaches_the_other_device uses it
  red_under: the check dropped (`trashed_at.is_none() && false`)
```

The one-card sentence takes the full stop the screen's other sentences
carry, "Restored on another device — not deleted.", and the
description's Context and Acceptance Criteria say the same; the earlier
deviation is withdrawn.

A stale `keepclone-core` artifact in the shared target: with source
identical to the commit, `deleting_forever_a_note_this_device_does_not_
hold_is_refused` answered `Done` while the refusal tests passed — no
version of this branch's `delete_forever` does that. Touching
`application/notes.rs` rebuilt the crate and it passed. Cause not
found; the gate below ran after a forced rebuild.
