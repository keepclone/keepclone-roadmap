# Log: B175

## Assumptions, checked at b01bcaf4

- `_leaving` has two callers, `trashIt` and `deleteForever`: held
  (`open_note_editor.dart` 1902 and 1905 at the base; `grep _leaving`
  finds no other).
- No test depends on `_leaving` not notifying: held. The whole suite
  is green with the `_notify()` in.
- The plan's line numbers (`_leaving` 1908-1914, `leave()` 444-466,
  `_picksAnswered` 479-483, `_takesPictures` 2089-2090) match the tree.

## The red test needs the pick to meet an attach in flight

The plan's checklist says: hold the first attach, then Delete. Under
`_InOrder` that cannot happen: the more sheet reads the note before it
opens (`readStamps`), and that read queues behind the held attach, so
the sheet only opens once the attach has answered. The real bridge
orders the same way. The test helper instead holds the picker's answer,
opens the more sheet and the question, then holds the first attach and
lets the picker answer while the question is up (the question does not
stop the pick), and only then answers Delete. The Trash then meets an
attach in flight and two pictures not yet sent.

## What the base shows, and what it does not

At the base, five of the six new tests are red, each on the picture
count: one of three on the note (two of three refused or undecodable:
0 or 1 of 2). The notice-and-Undo half was not red at the base with
this fake: a variant with no Trash hold, the in-flight attach refused
too large, ended with the notice showing at the base too. The fake
answers the Trash a few microtasks after the refusal, so the pick's
sentence lands first; the real bridge's timing is not the fake's. That
variant said nothing about the change and was dropped. The order the
change guarantees is shown instead with the Trash held: the pick's
sentence is on screen while the Trash waits, then the notice replaces
it.

The "while it waits" test passes at the base, which has no wait. It
guards the order instead: with `_left = true` moved after the wait it
fails (`Expected: 'milk', Actual: 'milk and eggs'`). It cannot see the
`_notify()` in `_leaving`: the question's pop rebuilds the screen
anyway, so the fields lock with or without it. A check that the body
lost focus was tried and dropped: the route hands focus back to the
body after the question closes, whatever `_followTheWayOut` did, and a
read-only field opens no keyboard, so focus there is not a keyboard on
screen. The `_notify()` stays, as in `leave()`, so the lock does not
depend on a dialog having just closed.

## The fake trashes and restores

`_Note` in `note_pictures_test.dart` now answers `TrashWindow`, sets
`trashedAt` on `Trash`, clears it on `Restore`, and refuses an `Edit`
on a trashed note with `NoteInTrash`, as the core's `notes.rs` does.

Lead, review round 1: exit back, 2 findings (no test fails on the kept Undo itself without the fix, though a probe with a picture the picker cannot read shows one is in reach; the "more sheet not offered" absence check in the while-it-waits test cannot fail), no RFC; the reviewer ran three mutations. The picker that never answers holding the Trash for ever is the plan default the lead keeps.

## Review round 1

Rebased onto bed70a1f (B174, B141) with no conflict; the Delete table
in `editor.md` keeps B174's Undo rows and this task's row.

1. **The kept Undo now has a test that fails without the fix.** Added
   "a picture that cannot be read, decoded after the Delete, leaves
   the notice and its Undo showing": Delete answered while the picker
   still holds its answer, with one picture it cannot read. Nothing
   is in flight at the core, so without the wait the Trash answers at
   once, the notice shows, and the pick's sentence lands after it.
   With `_leaving`'s body put back to the base's it fails:
   `Found 0 widgets with text "Note moved to trash"`. With the fix it
   passes. It also covers Delete during the decode.
2. **The more-sheet check moved to where it can fail.** In the
   attach-held test the sheet's read waits behind the held attach, so
   More's guard was never reached; the check and the claim are gone
   from that test's name. A new test, "while it waits for the picker,
   More opens no sheet", answers Delete before the picker answers, so
   nothing is queued at the core and the read would answer. With
   `finishing ||` removed from More's `onPressed` it fails
   (`Found 1 widget with type "ListTile"`), as does B132's existing
   "the more sheet is not offered while back waits for a pick".
Lead, review round 2: exit accept, 0 findings, no RFC. Accept waits for B114 to land (its suites are running on the same main), then a rebase and the mobile gate.
Lead: rebased onto main 575d0e68 (clean; B114 touched sync, not the editor): tip 88afcfd0; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1822 passed.
