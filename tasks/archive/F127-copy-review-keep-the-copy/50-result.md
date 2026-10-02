# F127 — result

## Commit

```text
feat(sync): let the copy review keep the copy, with an undo

The review offered Keep both and Delete the copy: a person back after
the horizon could not keep their own edit on the note, which the old
client's Keep mine did. F147 gave the core KeepCopyContent; the review
now sends it as Keep the copy, between Keep both and Keep the note.
Each keep-one closes the review and offers an Undo that restores the
copy; Keep both says both notes were kept. ADR-0027 records that the
marking is the notice every outcome ends, so the undo brings the copy
back and not the marking.

Closes F127
```

## Summary

- The review draws three outcomes where both notes read and neither is
  in the trash: *Keep both* (filled), *Keep the copy*, *Keep the note*
  (the old *Delete the copy*, same two commands), each with its
  sentence; V2/V3 as defaulted.
- *Keep the copy* is one `KeepCopyContent{copy_id}`, sent through
  `SyncPresence.keepCopyContent` (command, then `readNotices`, as
  `acknowledge`) while both notes are open; the screen then pops and
  its `dispose` closes both. No Dart writes one note onto another, and
  nothing trashes `notice.noteId`.
- After a keep-one the page beneath says "Copy moved to trash" with
  *Undo* = `Restore{copy_id}` (`persist: false`, so it times out like
  the list's); a refused Undo is said. After *Keep both* it says "Both
  notes kept", no Undo (V4, V5, V9). An outcome that lands after the
  person pressed back is still said on the page beneath.
- A *Keep the copy* refusal naming either note (`NoSuchNote`,
  `NoteInTrash`) re-reads both notes and redraws the copy-alone or
  notice-alone case with no snackbar (V10); any other refusal, including
  `NoSuchNotice`, is said and the screen stays (V11).
- *Keep the copy* is hidden wherever the note is not compared — gone,
  trashed, and so always for `DeletedElsewhere` — by the one guard
  *Keep the note* already had (V8).

## Changes

```yaml
mobile/lib/core/core_sync.dart:     keepCopyContent(copyId), documented with its refusals
mobile/lib/sync/sync_presence.dart: keepCopyContent - the command, then readNotices
mobile/lib/sync/copy_words.dart:    keepTheCopyLabel, keepTheNoteLabel (was deleteTheCopyLabel),
                                    keepTheCopyExplanation (the old client's sentence),
                                    keepTheNoteExplanation (renamed, same sentence),
                                    keepBothAloneExplanation (was keepTheCopyExplanation),
                                    copyMovedToTrash, undoLabel, bothNotesKept;
                                    the "no third outcome" comment is gone
mobile/lib/sync/copy_review_screen.dart:
                                    the third outcome and its order; _finish takes what to
                                    say afterwards and which refusals re-read; the Undo as a
                                    top-level function over the seam and the copy id; class
                                    and _onEvent docs say three outcomes and their own writes
mobile/test/sync/copy_notice_test.dart:
                                    group "the three outcomes" (16 tests); guards on the old
                                    tests extended to Keep the copy; _World answers
                                    KeepCopyContent and Restore; pumpReview pushes over a page
mobile/doc/architecture/sync.md:    three outcomes, the snackbars and undo, the refusal
                                    re-read, the guard, Local events; "an adopt command" gone
doc/adr/0027-fork-detection-and-resolution.md:
                                    the drafted 2026-09-24 revision, and revised:
```

## Deviations from the plan

- **Keep both says "Both notes kept" only where two notes were on
  screen.** Where the copy stands alone (note gone, trashed,
  `DeletedElsewhere`) it pops and says nothing: "both notes" would name
  a note the reader cannot see, the same reason its explanation already
  changes there. V4's text did not distinguish the case; one line in
  `_keepBoth` to change if the maintainer wants it said everywhere.
- **The explanation constant was renamed with its label**
  (`keepTheNoteExplanation`); the plan named only the label's rename.
- **`pumpReview` now pushes the review over an empty Scaffold** so a
  snackbar said after the pop has a page to show on; the test file is
  in scope, `test/support/` is untouched.
- **The ADR entry sits at the top of Revisions**, beside the newest
  (September entries run newest-first); the text is the plan's draft.
  It is r5-adjacent and user-owned, so it needs the maintainer's eye at
  acceptance.

## Tests

- `cd mobile && fvm flutter test`: `01:24 +1433: All tests passed!`
  (baseline 1417 + 16).
- `fvm flutter analyze`: no issues. `fvm dart format .`: 0 changed.
- Every load-bearing claim was seen red before the screen change, and
  again under the plan's named mutation on the finished screen
  (`40-log.md`, with each red line).
- Grep lines, `cairn adr check`, `cairn arch check`: as the plan asks
  (`40-log.md`).

### On a phone

A copy notice needs a device that comes back after the account's
compaction horizon (or whose note was deleted for good elsewhere) — two
devices, an edit held offline past compaction. No phone or emulator was
used in this execution, and none of that can be set up from a widget
test run. What a physical phone still has to check, once such a notice
exists:

1. Review → the three buttons in order, readable at the largest font
   scale, the three sentences under them.
2. *Keep the copy* → the list, "Copy moved to trash" with *Undo*, the
   banner gone, the note now reads as the copy (pictures included).
3. *Undo* → the copy is back in the list as a note of its own; no
   banner returns.

Dropped by the maintainer on 2026-10-03: never run on a device; not
tracked further.

Standing in for it: the widget tests in "the three outcomes" against
`FakeCoreClient`, and F147's core tests for the write itself.

## Documentation

`mobile/doc/architecture/sync.md` and `ADR-0027` as above. Left alone:
ADR-0027's `built_note` (it names the Dart client and the web shell,
not this one — `D013` points client decisions at the shell), and
`refusalSentenceFor` (no `NoteInTrash` sentence; boundary).

## Findings to file

- **A refusal after the person left the review is not said.** Both
  refusal branches of `_finish` still return on `!mounted`, so back
  pressed while an outcome is on its way, followed by a refusal, says
  nothing. The success path now speaks on the page beneath; the
  refusal paths were left as they were (not in review round 2's ask).
- **`NoSuchNotice` leaves a stale review** (V11): every outcome says
  "This copy has already been dealt with." and stays, offering buttons
  that will all be refused the same way. F147 suggested closing on it.
- **Keep the note does not re-read on a note-naming refusal.** Its
  `Trash{copy_id}`, refused for a copy gone elsewhere since the read
  (`NoSuchNote`; what `Trash` answers for a copy already in the trash
  was not checked), says the refusal and stays on a stale comparison,
  where Keep the copy now redraws the notice alone.
- **`refusalSentenceFor` has no `NoteInTrash` sentence**: it says "That
  could not be done. Try again.", which is false for a note in the
  trash wherever that refusal reaches a surface.

## Follow-up

None beyond the findings above.
