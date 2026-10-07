# B096 log

## Assumptions (30-plan.md, Definition of done), checked at ae5d984f

- `showNoteColourSheet` is called from exactly two places: held.
  `grep` finds `notes_list_screen.dart:552` and
  `note_editor_screen.dart:826`, plus the sheet's own test.
- `_followTheTrash` is the only listener that says the trash flip, and
  it closes no route: held. `sayItWasMovedToTrash` has one caller, and
  the listener popped nothing.
- `_Keep` refuses with `refusing` / `refusingWith` and throws with
  `gone`: held.

## How the list reaches the sheet

The plan left this open. The sheet's `onChosen` now answers a
`Future<bool>`: whether the colour took. On false the sheet pops itself,
and only while its route is current. That covers both Risks in one
place: a sheet already put away, or under a popup opened since, is not
current; a second refusal finds the route already popped (a popped
route is not current from the pop on). The list answers
`outcome?.isClean ?? false`; the editor answers true at once, since its
own refusals close popups through the lock, the trash or the gone
close.

Order differs from the plan's wording: `_run` says its sentence, then
the sheet pops, a microtask later. After the frames settle the result
is the same: the snackbar is on screen and hit-testable. `_run` is
untouched, as the Boundaries ask.

## An existing test changed

`the more sheet's Delete asks first / a note trashed elsewhere while it
asks ...` tapped Delete in "Delete note?" after a trash from another
device. The trash flip now closes that question as dismissed (the lock's
behaviour since B139, applied to the trash by this plan), so the tap
found nothing. The test now taps only if the question is still up, and
also checks that the question is gone and the trash sentence is where a
tap reaches it. Its claims (nothing trashed again, editor open and
locked, no trash notice) are unchanged. It was added by 6718c10e, not
by B139; B139's tests are unchanged.

## A second existing test changed

`no_secret_is_rendered_test.dart`'s refused walk taps a colour and
then taps at (10, 10) to close the sheet. The refused colour now closes
the sheet itself, so the tap landed on the selection bar and ended the
selection; the label step after it found no `Label`. The walk now
closes the sheet only if it is still up.

## Editor fake

The editor test's `_Note` answered `SetColour` with Done on a trashed
note. It now refuses `NoteInTrash`, as the core's
`writes_into_the_note` does.

Lead, review round 1: exit back, 1 finding (the renamed editor test "a note trashed elsewhere while it asks closes the question..." cannot fail: _tapIfStillUp taps Delete while the question is up, which closes it either way), no RFC; the reviewer ran five mutations and three probes.

## Review round 1

Finding 1, fixed. The test now checks "Delete note?" is up before the
trash flip, and after it, before any tap, that the question is gone and
the trash sentence can be tapped. The tap is dropped: once the question
is gone it proves nothing. Renamed "a note trashed elsewhere while it
asks closes the question as dismissed, says the trash where it can be
seen, and stays open and locked". With `_closePopupsOverTheEditor()`
removed from `_followTheTrash`, it fails at the question check (the
question still found), next to the colour-sheet test. editor.md's
reason is corrected: the question would cover the sentence and ask to
trash a note already in the trash; the base never trashed it twice.

Rebased onto 6efa77af with no conflict.
Lead, review round 2: exit accept, 0 findings, no RFC; main 6efa77af is in the branch (two commits, one Closes footer).
