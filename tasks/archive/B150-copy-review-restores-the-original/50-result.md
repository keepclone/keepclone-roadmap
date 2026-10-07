# Result

## Commit

```text
fix(sync): let the copy review restore the note it asks to restore

Over a note in the trash the review said "Restore it first to compare
the two" and offered only Got it, so comparing meant leaving, finding
the note in the trash and coming back. It now offers Restore the note
under Got it; the screen stays, reads both notes again and draws the
comparison with its three outcomes. A note purged meanwhile redraws
the copy alone; any other refusal is said.

Closes B150
```

Committed as `d3be564d (rebased by the lead onto main 32f04583 as 5f247661)` on `fix/B150-copy-review-restores-the-original`,
on top of main's `d33105ec`, under the lead's brief, which took over
the commit and the status changes: no `roady task start` or
`roady task review` was run by this session.

## Summary

Option (a), as decided by the lead. The plan's V1-V6 were taken as
written. *Restore the note* is an outlined button under *Got it*, drawn
only beside a note in the trash. It sends `Restore{note_id}` and, on
`Done`, reads both notes itself: the screen does not listen to its own
`Local` changes. A `NoSuchNote` for the note reads again and draws the
copy alone with nothing said. Any other refusal is said and the screen
stays; after back it is said on the page beneath.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| Pressing Restore sends `Restore` and redraws the two-note review with its three outcomes | test "Restore the note sends Restore for the note, and the review stays to show both notes and the three outcomes" passes. With the re-read after `Done` removed (mutation run), it fails; see Tests |
| A refused Restore redraws to the copy-alone case | test "a note purged before Restore the note lands leaves the copy alone, with nothing said over it": the fake refuses `NoSuchNote` itself, as the core does for a note it does not hold |
| `sync.md`'s outcome table gains the button | `mobile/doc/architecture/sync.md`: a `Restore the note` row in the outcome table, a paragraph on its refusals, the trashed-note row, and the `Local` paragraph |
| `fvm flutter analyze` and `fvm flutter test` are clean | analyze: "No issues found!"; test: "+1794: All tests passed!" |

Further tests: the button is drawn under *Got it*; nothing offers a
restore beside a gone note or beside two notes, counting widgets below
the screen (`skipOffstage: false`); any other refusal is
said and the button can be pressed again; a refusal after back is said
on the page beneath.

## Changes

- `mobile/lib/sync/copy_words.dart`: `restoreTheNoteLabel` and
  `restoreTheNoteExplanation`; *Got it*'s doc no longer calls it the one
  way out.
- `mobile/lib/sync/copy_review_screen.dart`: `_restoreTheNote`, its own
  handler (not `_finish`, which pops); `_Review` draws the button where
  the note is in the trash; class and `_onEvent` docs updated.
- `mobile/test/sync/copy_notice_test.dart`: the fake's `Restore` clears
  `trashedAt` on a held note and refuses `NoSuchNote` for one not held;
  six new tests; two trashed-note test titles no longer say "one
  button".
- `mobile/doc/architecture/sync.md`: as in the table above, and one
  sentence saying `Restore` never answers `NoSuchNotice`, beside B123's
  paragraph that a `NoSuchNotice` from any way out closes the review.

## Tests

On the tip `d3be564d`:

- `cd mobile && fvm dart format .`: 0 files changed.
- `cd mobile && fvm flutter analyze`: No issues found.
- `cd mobile && fvm flutter test`: +1794, all passed.
- `cairn arch check`: no findings.
- Mutation, before the rebase: with the `_reread()` after a `Done`
  replaced by only clearing `_acting`, `fvm flutter test` gave "+1787
  -1: Some tests failed.". The one failure was "Restore the note sends
  Restore for the note, and the review stays to show both notes and the
  three outcomes". Reverted. On the base, the new tests do not compile:
  `restoreTheNoteLabel` does not exist there.
- Mutation, the reviewer's: the button also drawn under the three
  outcomes. `fvm flutter test` gave "+1792 -2: Some tests failed.". The
  after-restore test and the live-note test each failed with "Found 1
  widget with text "Restore the note"". Reverted.

## Device check

None run, none open: the plan implies no device step, and a horizon
copy cannot be made on demand on a device.

## Documentation

`mobile/doc/architecture/sync.md` updated as above.
`copyOfTrashedNoteExplanation`'s words left as they are (V6).

## Follow-up

None.
