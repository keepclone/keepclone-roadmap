# F127 — log

Branch `feat/F127-copy-review-keep-the-copy`, cut from `main` at
`1e2fb38`. `00-meta.yml`'s status was left to the lead, as instructed.

## Baseline (1e2fb38, before the first edit)

```text
cd mobile && fvm dart format .     Formatted 211 files (0 changed)
cd mobile && fvm flutter test      01:08 +1417: All tests passed!
grep "no third outcome|and not three" mobile/lib/sync/
  mobile/lib/sync/copy_review_screen.dart:33  (copy_words.dart:127 too
  on main; it was edited before this grep ran)
grep "an adopt command" mobile/doc/architecture/sync.md   76
grep -c F127 doc/adr/0027-...                             0
cairn adr check                                           no findings
cairn arch check | grep -c mobile/                        0
```

## Red before the fix

Words, the `CoreSync` extension and `SyncPresence.keepCopyContent`
first (so the tests compile), the screen only mechanically renamed;
then the tests. `copy_notice_test.dart` on that tree:

```text
00:02 +13 -1: the review a live note beside a live copy offers the comparison and all three outcomes [E]
00:02 +25 -2: the three outcomes they read Keep both, Keep the copy, Keep the note, top to bottom [E]
00:03 +25 -3: the three outcomes Keep the copy sends the one command that writes, for the copy [E]
00:03 +25 -4: the three outcomes Keep the copy is sent while both notes are open, and both are closed after it [E]
00:03 +25 -5: the three outcomes after Keep the copy the review closes and says the copy went to the trash [E]
00:03 +25 -6: the three outcomes Keep the copy's Undo restores the copy [E]
00:03 +25 -7: the three outcomes Keep the note's Undo restores the copy [E]
00:03 +25 -8: the three outcomes Keep both says both notes were kept, with nothing to undo [E]
00:03 +25 -9: the three outcomes a refused Undo is said [E]
00:03 +25 -10: the three outcomes the banner stops showing the notice after Keep the copy [E]
00:04 +25 -11: the three outcomes its own local changes to the two notes open neither again [E]
00:04 +25 -12: the three outcomes a note put in the trash before Keep the copy lands leaves the copy alone, with nothing said over it [E]
00:04 +25 -13: the three outcomes a copy put in the trash before Keep the copy lands leaves the notice alone [E]
00:04 +25 -14: the three outcomes a notice already dealt with is said, and the screen stays [E]
```

Most of those are red because the button is not there at all, so each
claim was also taken red under the plan's own mutation, on the finished
screen, one at a time, restored after each:

```text
send notice.noteId to KeepCopyContent
  Keep the copy sends the one command that writes, for the copy [E]
  Keep the copy is sent while both notes are open, ... [E]
  the banner stops showing the notice after Keep the copy [E]
Trash(note) + acknowledge instead (the old plan)
  Keep the copy sends the one command that writes, for the copy [E]
  (+ sent while both open, both NoteInTrash tests, NoSuchNotice test)
close both sessions before sending
  Keep the copy is sent while both notes are open, and both are closed after it [E]
swap the two keep-ones
  they read Keep both, Keep the copy, Keep the note, top to bottom [E]
drop the snackbar after Keep the copy (afterwards: null)
  after Keep the copy the review closes and says the copy went to the trash [E]
Undo restores notice.noteId
  Keep the copy's Undo restores the copy [E]
  Keep the note's Undo restores the copy [E]
drop the Undo action
  Keep the copy's Undo restores the copy [E]
  Keep the note's Undo restores the copy [E]
  a refused Undo is said [E]
add an Undo action to Keep both's snackbar
  Keep both says both notes were kept, with nothing to undo [E]
drop readNotices from SyncPresence.keepCopyContent
  the banner stops showing the notice after Keep the copy [E]
drop the compared != null guard around Keep the copy
  its review says the note was deleted and shows the copy alone [E]   (DeletedElsewhere)
  a note that is no longer there leaves the copy and one way out [E]
  a note in the trash leaves the copy and Keep both only, ... [E]
  a note trashed on another device while the review is open takes both keep-ones away [E]
guard Keep the copy on account != null only
  a note in the trash leaves the copy and Keep both only, ... [E]
  a note trashed on another device while the review is open takes both keep-ones away [E]
route a note-naming refusal to _finish's snackbar (rereadOn: _never)
  a note put in the trash before Keep the copy lands leaves the copy alone, ... [E]
  a copy put in the trash before Keep the copy lands leaves the notice alone [E]
keep the no-snackbar branch but drop the re-read
  (the same two) [E]
pop on NoSuchNotice
  a refused acknowledgement is said, and the screen stays [E]
  a notice already dealt with is said, and the screen stays [E]
listen to Local NoteChanged as well
  its own local changes to the two notes open neither again [E]
swallow a refused Undo
  a refused Undo is said [E]
```

## Decisions taken inside the plan

- **Tests push the review over a page.** `pumpReview` put the review
  at `home:`, so a pop left no Scaffold and a snackbar said after it
  had nowhere to show. It now pushes the review over an empty
  `Scaffold`, as the banner pushes it over the list; every earlier test
  still passes under it. Outcome taps go through `_World.choose`, which
  scrolls first: three outcomes and two versions overflow the test
  surface.
- **Keep both where the copy stands alone says nothing.** V4 says
  Keep both says "Both notes kept"; beside a copy whose note is gone or
  in the trash that describes a note the reader cannot see (the same
  reason Keep both's explanation already changes there). So the
  snackbar is said only where the note was compared. Not in the plan's
  wording; recorded in the result as a deviation for the maintainer.
- **`deleteTheCopyExplanation` renamed `keepTheNoteExplanation`**, with
  the label it stands under (the plan renamed the label and left the
  explanation's name unsaid). The sentence is unchanged, and
  `_deleteTheCopy` keeps its name and its two commands.
- **The re-read on a refusal is `_keepTheCopy`'s alone.** `_finish`
  takes a `rereadOn` predicate that defaults to never, so Keep both and
  Keep the note keep `_finish`'s say-and-stay exactly.
- **The Undo is built from the seam and the copy id only**, as a
  top-level function: it is pressed after the review has been
  disposed.
- **ADR-0027's entry sits at the top of Revisions.** The list is
  newest-first for September, oldest-first below; the new entry went
  beside the newest. The text is the plan's draft with the date filled
  in; `revised:` gained 2026-09-24. No edge, bind, `built:` or earlier
  entry was touched. `cairn adr check`: no findings.

## Done gate (final tree)

```text
cd mobile && fvm dart format .      Formatted 211 files (0 changed)
cd mobile && fvm flutter analyze    No issues found! (ran in 34.1s)
cd mobile && fvm flutter test       01:33 +1430: All tests passed!
                                    (baseline 1417 + 13 new)
grep -c "Command.keepCopyContent" mobile/lib/core/core_sync.dart   1
grep -rln "keepCopyContent(" mobile/lib
  mobile/lib/core/core_sync.dart
  mobile/lib/sync/sync_presence.dart
  mobile/lib/sync/copy_review_screen.dart
grep -n "trash(widget.notice.noteId" .../copy_review_screen.dart    (nothing)
grep -rn "no third outcome\|and not three" mobile/lib/sync/         (nothing)
grep -n "an adopt command" mobile/doc/architecture/sync.md          (nothing)
grep -c "F127" doc/adr/0027-fork-detection-and-resolution.md        1
cairn adr check                                                     no findings
cairn arch check | grep -c "mobile/"                                0
```

`git diff --stat`: the plan's seven files and no other.

## Review round 2

The reviewer verified round 1 and found one defect and three small
issues, plus one optional nit; all five were fixed and amended into the
one commit.

- **The keep-one snackbar never dismissed.** A `SnackBar` with an action
  defaults to `persist: true`; the old client and this shell's list set
  `persist: false` on exactly these. `_sayCopyTrashed` now does, with
  the list's reason. New test "what Keep the copy says goes away on its
  own" (pumps 30 s), red before the fix:
  `00:05 +30 -1: the three outcomes what Keep the copy says goes away on its own [E]`
- **The `NoSuchNote` re-read arm was untested.** New test "a note
  deleted for good before Keep the copy lands leaves the copy alone,
  with nothing said over it". Green on the round-1 code (the arm was
  there); red with the arm dropped from `_namesEitherNote`:
  `00:06 +37 -3: the three outcomes a note deleted for good before Keep the copy lands leaves the copy alone, with nothing said over it [E]`
- **Back during a keep-one in flight landed it silently.** `_finish`
  returned on `!mounted` before both the pop and `afterwards`; now only
  the pop is guarded, and the messenger read before the await speaks.
  Driven from the fake with `_HeldReply` holding `KeepCopyContent`,
  popping the route, then releasing. New test "a review left while Keep
  the copy is on its way still says what it did", red before the fix:
  `00:05 +30 -2: the three outcomes a review left while Keep the copy is on its way still says what it did [E]`
  The refusal paths still return on `!mounted`: a refusal after the
  person left is not said. Not asked for; left as it was.
- **`copy_words.dart` comments:** the keep-one comment now says the
  copy can be restored and that the note keeps the copy's content
  after *Keep the copy*. `copyOfTrashedNoteExplanation`'s comment
  names *Keep the note* and *Keep the copy* instead of "deleting the
  copy".
- **ADR-0027 nit:** the last sentence of the entry's middle paragraph
  now says re-raising the notice would need a second record of the
  decision, the second write the 2026-08-21 derived marking avoided,
  instead of "the stored flag that revision declined". Nothing else in
  the record was touched. `cairn adr check`: no findings.
- `mobile/doc/architecture/sync.md` gained the two behaviours: the
  undo does not persist, and an outcome that lands after back is still
  said (doc only, written while the final suite ran).

### Gate, round 2

```text
cd mobile && fvm dart format .      Formatted 211 files (0 changed)
cd mobile && fvm flutter analyze    No issues found! (ran in 8.8s)
cd mobile && fvm flutter test       01:24 +1433: All tests passed!
                                    (baseline 1417 + 16 new)
grep -c "Command.keepCopyContent" mobile/lib/core/core_sync.dart   1
grep -rln "keepCopyContent(" mobile/lib
  copy_review_screen.dart, core_sync.dart, sync_presence.dart
grep -n "trash(widget.notice.noteId" .../copy_review_screen.dart    (nothing)
grep -rn "no third outcome\|and not three" mobile/lib/sync/         (nothing)
grep -n "an adopt command" mobile/doc/architecture/sync.md          (nothing)
grep -c "F127" doc/adr/0027-fork-detection-and-resolution.md        1
cairn adr check                                                     no findings
cairn arch check | grep -c "mobile/"                                0
```
