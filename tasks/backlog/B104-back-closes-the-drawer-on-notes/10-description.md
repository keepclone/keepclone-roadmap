# Close the drawer on back in Notes instead of leaving the app

# Abstract

On Notes with the drawer open, the system back gesture closes the app.
It should close the drawer. The widget test for this passes, but the
phone does not behave the same way: while the screen says it can pop,
Android's back never reaches Flutter's drawer.

# Context

## What was seen

Device check of 2026-09-24, build `044e912`, Galaxy S23 (Android 14 or
later, predictive back). `B095` step 5: in Notes, open the drawer and
press back. The app closed. In Archive (step 4) the drawer closed as
it should.

## Why the phone and the test differ

`NotesListScreen` wraps its scaffold in a `PopScope` with
`canPop: !selecting && _showing == NotesDestination.notes`
(`mobile/lib/notes/list/notes_list_screen.dart`, `build`). On Notes
with nothing selected, `canPop` is true, so Flutter tells Android that
the app may take the back gesture itself. Under predictive back,
Android then finishes the activity. The drawer's own route history
entry never gets the back event.

The widget test drives `handlePopRoute`, which goes through Flutter's
route stack. There the open drawer takes the pop before the
`PopScope` is asked. That is why the test passes and the phone fails.

On Archive, `canPop` is false, so back reaches `_stepBack`. It closes
the drawer first (B095 already orders the steps as drawer, then
selection, then destination).

## The fix

`canPop` is false while the drawer is open, on every destination and
on Notes too. `_stepBack` already closes the drawer first. The screen
needs to know whether the drawer is open for its `build`, for example
from `onDrawerChanged`, which the scaffold already reports.

## Widget tests cannot see this

A widget test that sends a pop through `handlePopRoute` does not see
this kind of fault, because Flutter's route stack is not the path
Android takes when `canPop` is true. A test can check the contract
instead: with the drawer open, the screen's `PopScope` answers
`canPop == false`. It could also check what the framework reports to
the platform (`SystemNavigator.setFrameworkHandlesBack`, sent over the
`flutter/navigation` channel) after the drawer opens.

# Goal

On every destination, including Notes, back with the drawer open
closes the drawer and keeps the app open. A test fails if the screen
lets the platform take back while the drawer is open.

# Acceptance Criteria

- With the drawer open, the screen's `PopScope` has `canPop` false on
  Notes, Archive, Trash and a label view. A widget test checks this,
  and it fails on today's code for Notes.
- Back with the drawer open on Notes closes the drawer and leaves the
  app open. A second back on Notes closes the app (B095 step 1 stays
  true).
- The drawer, selection, destination order of `_stepBack` stays as it
  is.
- `mobile/doc/architecture/notes-list.md` gets a `trap:` block: a
  `PopScope` that can pop hands back to the platform under predictive
  back, and `handlePopRoute` in a widget test does not show it. It
  sits next to the existing trap "A PopScope that cannot pop keeps
  the drawer open".
- B095 steps 4, 5 and 7 pass on the phone.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- Device check of 2026-09-24 on build `044e912`,
  `{keepclone}/screenshots/phone-checks-044e912.md`,
  B095 step 5
- `mobile/lib/notes/list/notes_list_screen.dart`: `build` (the
  `PopScope`), `_stepBack`, `onDrawerChanged`
- `B095` (archive): its 50-result.md and the widget test that drives
  `handlePopRoute`
