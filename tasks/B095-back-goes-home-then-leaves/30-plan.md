# Plan: back goes to Notes, then leaves the app

## Defaults taken (open to veto)

The maintainer was absent during preparation. The rule itself is
theirs (2026-09-23); these are the defaults preparation took around
it.

| # | Question | Default taken | Alternative | Why this one |
| --- | --- | --- | --- | --- |
| V1 | Does back with the drawer open close the drawer first? | Yes, on every destination, Notes included | Back goes home under the open drawer | Android convention and Keep. On Notes the framework already does it; elsewhere the screen has to (see Analysis). |
| V2 | Does back with a selection open clear it first? | Yes, and the destination stays; the next back goes home | One back clears the selection and goes home | Kept from today; Android's contextual action mode ends on back and nothing else. |
| V3 | Does Notes keep its scroll position across a trip to another destination and back? | No. Back does exactly what the drawer's Notes tile does: Notes opens at the top | Remember the Notes offset on leaving it and restore it after the first window lands | One rule, one code path. Restoring means holding an offset across a view close and re-open, and aiming at it before the masonry has laid out that far. Worth a task of its own if the maintainer wants it. |
| V4 | Does back from a label view go to Notes or to the destination it was chosen from? | Notes, always | The previous destination (a history) | The maintainer's rule: one step to Notes, then out. Keep keeps no history between drawer destinations. |
| V5 | Where do the new tests live? | A new file, `mobile/test/notes/list/notes_list_back_test.dart`; the two old tests in `trash_view_test.dart` are removed | Add to `trash_view_test.dart` and `notes_list_label_test.dart` | The rule spans every destination; one file states it whole. |

## Analysis

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  build (:688-704):
    PopScope(canPop: !selecting,
      onPopInvokedWithResult: if (!didPop) _selection.clear())
  _showing: the NotesDestination field; NotesDestination.notes at start
  _show(destination) (:639-647): no-op when already showing; leaves the
    trash, sets _showing, enters the trash if it is one, then
    OpenNotesView.showAnother. The drawer's tiles call it; so does
    _readLabels when a label's view loses its label (F142, B073).
  _scaffold: onDrawerChanged reads the labels on open; the drawer's
    edge swipe is off while selecting; the plus is off while selecting
    and in the trash.
mobile/lib/notes/list/open_notes_view.dart:
  showAnother clears the id and the cards and notifies, so the body
  draws the spinner and the scroll view leaves the tree. The next one
  attaches at offset 0 (no PageStorageKey anywhere in lib/). This is
  why Notes opens at the top from the drawer today (V3).
mobile/test/notes/list/trash_view_test.dart:366-379:
  "back from $destination leaves the screen", Archive and Trash, via
  navigator.maybePop() with a route underneath ('open the list')
mobile/test/notes/list/notes_list_selection_test.dart:
  "the system back leaves the mode, not the screen" (on Notes, through
  tester.binding.handlePopRoute()); stays as it is
frontend/: PopScope(canPop: !state.selecting); back left the app from
  every destination
```

The framework fact (Flutter 3.41.9):

```yaml
material/drawer.dart:526-551:
  an opening drawer adds a LocalHistoryEntry to its ModalRoute;
  popping that entry closes the drawer
widgets/routes.dart:2037-2045 (ModalRoute.popDisposition):
  any PopEntry with canPop false -> doNotPop, checked before
widgets/routes.dart:942-947 (LocalHistoryRoute.popDisposition):
  a local history entry -> pop
widgets/navigator.dart:5553-5561 (maybePop):
  doNotPop -> route.onPopInvokedWithResult(false); nothing pops
```

So with `canPop: false` and the drawer open, back does not close the
drawer. It calls the screen's handler with `didPop` false. Today that
never happens (the drawer cannot open while selecting). After this
change it happens on every destination but Notes.

## Implementation Strategy

`canPop` is true only on Notes with nothing selected:

```dart
canPop: !selecting && _showing == NotesDestination.notes
```

The handler, on `didPop` false, takes the first step that applies, in
this order:

```text
the drawer is open   -> close it
a selection is open  -> clear it
otherwise            -> _show(NotesDestination.notes)
```

The drawer's state is read from the `Scaffold`, through a
`GlobalKey<ScaffoldState>` the State holds (`isDrawerOpen`,
`closeDrawer`). The handler reads like the rule, and the drawer stays
the Scaffold's to track.

Going home is `_show(NotesDestination.notes)`, the drawer tile's own
call: the trash is left, the plus comes back, the view re-opens under
the notes filter, and the drawer's mark follows `_showing`. No second
way to go home is written.

Rejected on the way:

```yaml
canPop true while the drawer is open (a _drawerOpen bool set in
  onDrawerChanged): lets the framework close the drawer, but adds a
  second copy of the drawer's state that has to follow its animation.
  The Scaffold already holds it.
a route per destination (push Archive over Notes): back would come for
  free, but the bar would show an arrow instead of the menu button,
  and the B071 decision of one screen with one view is undone.
remembering the Notes offset: V3.
```

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  build: canPop and the handler as above; the comment on PopScope says
    the three steps and why the drawer is closed by hand (a pointer to
    the trap, not the trap's prose)
  _NotesListScreenState: a GlobalKey<ScaffoldState>, given to the
    Scaffold in _scaffold
mobile/test/notes/list/notes_list_back_test.dart (new):
  the claims under "What the tests must show"
mobile/test/notes/list/trash_view_test.dart:
  remove the "back from $destination leaves the screen" loop (:366-379)
mobile/doc/architecture/notes-list.md:
  "One screen, several destinations": back goes to Notes from any
    other destination, in the order drawer, selection, destination;
    Notes opens at the top, as from the drawer; back from Notes leaves
    the app
  "Selecting notes": the sentence "PopScope is the only pop this screen
    intercepts" is no longer true; say what it intercepts now, or point
    to the section above
  a trap heading, for example "A PopScope that cannot pop keeps the
    drawer open", with a trap block binding
    mobile/lib/notes/list/notes_list_screen.dart, and the prose from
    the Analysis (file and line references into the Flutter 3.41.9
    sources)
```

## What the tests must show

Each through the system back (`tester.binding.handlePopRoute()`, as
the selection test does), on the fake core client. Each is seen red
before the change, except the Notes claim.

- Back from Archive shows Notes: the title, the plus, the last
  `OpenView` command carries `ViewFilter.notes()`, and the drawer, when
  opened, marks Notes.
- The same from Trash, where the trash's bar and its actions are gone
  as well.
- The same from a label's view.
- Back from Notes leaves the screen (a route underneath is shown).
- Back from Archive and then back again leaves the screen: two presses
  from any destination are enough.
- With the drawer open on Archive, back closes the drawer and Archive
  is still showing; the next back goes to Notes.
- With the drawer open on Notes, back closes the drawer and the screen
  stays.
- With a selection open on Archive (or a label's view), back clears
  the selection and the destination stays; the next back goes to
  Notes.

## Task Checklist

- [ ] Baseline: `fvm flutter analyze` and `fvm flutter test` in
      `mobile/`, before any edit.
- [ ] Write `notes_list_back_test.dart`; see each claim go red for the
      reason it names (the Notes and Notes-drawer claims pass today).
- [ ] Remove the two old tests from `trash_view_test.dart`.
- [ ] Change `canPop` and the handler; add the Scaffold key.
- [ ] Update `notes-list.md`, including the trap.
- [ ] `fvm dart format .`, then the done gate.

## Boundaries

```yaml
do not touch:
  mobile/lib/notes/list/widgets/note_card.dart,
  mobile/lib/notes/list/masonry_section.dart:
    T073 is executing there
  _readLabels, _kept, _heard, _covered, _covering, _labelsOwed:
    F142's and B073's rule for a deleted label, and B081 (ready)
    changes _kept; B095 only calls _show, as they do
  _show and OpenNotesView.showAnother:
    going home is the drawer tile's call, unchanged
  the batch-run edge (back during a run re-selecting refused notes):
    B057 owns it; do not fix it here
  NotesDrawer (widgets/notes_drawer.dart):
    the mark already follows _showing
  frontend/:
    a read-only reference
  the notes-list.md paragraphs on the card's lift and shadow:
    T073 edits them
no new dependency, no router (mobile/CLAUDE.md, Routing)
no remembered scroll offset (V3)
```

## Definition of done

```sh
cd mobile && fvm dart format .                    # changes no file
cd mobile && fvm flutter analyze                  # No issues found
cd mobile && fvm flutter test                     # all green
grep -c "testWidgets(" mobile/test/notes/list/notes_list_back_test.dart
                                                  # 8 or more
grep -n "leaves the screen" mobile/test/notes/list/trash_view_test.dart
                                                  # returns nothing
grep -n "canPop: !selecting," mobile/lib/notes/list/notes_list_screen.dart
                                                  # returns nothing
grep -n "leaves the app, as the old" mobile/doc/architecture/notes-list.md
                                                  # returns nothing
cairn context mobile/lib/notes/list/notes_list_screen.dart
                                                  # lists the new trap
cairn arch check                                  # no new finding
```

## Risks

- **A back press lands while the Notes view is still opening.** The
  first back sets `_showing` to Notes at once, so `canPop` is true on
  the next frame and a second back leaves the app, as in Keep.
  `_show`'s in-flight handling is unchanged.
- **The trash's actions outlive the trip home.** `_show` leaves the
  trash as the drawer does; a reply that lands after is said nowhere.
  The Trash test shows the trash's bar gone.
- **The drawer is mid-animation when back comes.** `isDrawerOpen`
  follows the drawer callback, which fires when opening starts. A back
  during the closing animation finds it closed and goes home. That is
  acceptable; it is what a second back would do anyway.
- **Predictive back on Android 14+.** With `canPop` false off Notes,
  the system shows no "back to home" preview there. Correct: back does
  not leave the app from those screens.
- **A merge conflict with B081 or B057** in `notes_list_screen.dart`.
  The regions differ (B081: `_kept`; B057: the batch run and the
  `PopScope` handler). Whichever lands second rebases; B057's back
  edge has to keep this task's order of steps.
