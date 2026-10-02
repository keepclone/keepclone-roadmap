# Close the drawer on back in Notes instead of leaving the app

# Abstract

On Notes with the drawer open, the system back gesture closes the app.
It should close the drawer, as Keep's does. The widget test for this
passes, but the phone does not behave the same way: while the screen
says it can pop, Android never hands the back to Flutter, so the
drawer never hears it.

# Context

## What was seen

Device check of 2026-09-24, build `044e912`, Galaxy S23 (Android 14 or
later, predictive back). `B095` step 5: in Notes, open the drawer and
press back. The app closed. In Archive (step 4) the drawer closed as
it should.

## What Keep does

Back with the drawer open closes the drawer and nothing else, on every
destination. A second back does what it would have done with the
drawer shut: from Notes the app closes, from Archive, Trash or a label
Notes shows (`B095`).

## Why the phone and the test differ

Android asks the framework, ahead of every back, whether it handles
back at all: `SystemNavigator.setFrameworkHandlesBack`, sent on each
`NavigationNotification`. When the last answer was `false`, Android
finishes the activity and Flutter hears nothing.

`NotesListScreen` is in the app's first route and wraps its scaffold
in a `PopScope` with `canPop: !selecting && _showing ==
NotesDestination.notes` (`mobile/lib/notes/list/notes_list_screen.dart`,
`build`). On Notes with nothing selected the route reports that it
does not handle back (it would bubble), and the framework sends
`false`. Opening the drawer adds a `LocalHistoryEntry` to the route,
but that only calls `changedInternalState`, which dispatches no
`NavigationNotification` in Flutter 3.41.9: the platform keeps the
`false` it had, and the back finishes the activity. A throwaway probe
in preparation showed it: with the screen as the first route, opening
the drawer sends nothing; with `canPop` false while the drawer is
open, it sends `true` on opening and `false` again on closing.

On Archive, `canPop` is false, the route reports `doNotPop`, the
framework sent `true` long before the drawer opened, and back reaches
`_stepBack`, which closes the drawer first.

`B095`'s tests are blind to this twice over. They drive
`handlePopRoute`, which starts where Android has already decided to
hand back to Flutter; and they run the screen over a host route, so
the navigator can pop and would report `true` anyway.

# Goal

On every destination, including Notes, back with the drawer open
closes the drawer and keeps the app open. A test fails if the app
tells Android it does not handle back while the drawer is open.

# Acceptance Criteria

- With the screen as the app's first route, the last
  `SystemNavigator.setFrameworkHandlesBack` the app sent is `true`
  while the drawer is open on Notes, Archive, Trash and a label view,
  and `false` on Notes with the drawer shut and nothing selected. A
  widget test checks this, and it fails on today's code for Notes.
- Back with the drawer open on Notes closes the drawer and leaves Notes
  showing. A second back leaves the screen (`B095` step 1 stays true).
- Back with the drawer open on a destination closes the drawer and the
  destination stays; with it shut, back behaves as `B095` decided.
- The drawer, selection, destination order of `_stepBack` stays as it
  is.
- `mobile/doc/architecture/notes-list.md` says the rule includes the
  drawer, carries a `trap:` block stating that a drawer opened under a
  `PopScope` that can pop on the first route leaves back with Android,
  and no longer says that the framework closes the drawer on Notes.
- `B095` steps 4, 5 and 7 pass on the phone.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- Device check of 2026-09-24, a debug build of main at `044e912`, by
  the maintainer on a Galaxy S23: `B095` step 5 (in Notes, open the
  drawer and press back) broke: back closed the app instead of the
  drawer. `B095`'s result records it
- `mobile/lib/notes/list/notes_list_screen.dart`: `build` (the
  `PopScope`), `_stepBack`, `onDrawerChanged`
- Flutter 3.41.9: `widgets/routes.dart` `_maybeDispatchNavigationNotification`
  (2137-2146) and `changedInternalState` (2224); `widgets/app.dart`
  `_defaultOnNavigationNotification` (1440-1450);
  `services/system_navigator.dart` `setFrameworkHandlesBack`
- `B095` (archive): its 50-result.md and
  `mobile/test/notes/list/notes_list_back_test.dart`
