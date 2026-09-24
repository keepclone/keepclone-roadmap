# Plan

## Analysis

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  build: >-
    PopScope(canPop: !selecting && _showing == notes). Nothing about
    the drawer reaches canPop.
  _stepBack: >-
    drawer (through _scaffoldKey.isDrawerOpen / closeDrawer), then
    selection, then _show(notes). Correct once back reaches it.
  _scaffold.onDrawerChanged: reads the labels when the drawer opens.
mobile/test/notes/list/notes_list_back_test.dart:
  _pump: the screen pushed over _Host, so it is never the first route.
  _back: tester.binding.handlePopRoute().
mobile/lib/main.dart: NotesListScreen sits in MaterialApp.home's route.
mobile/doc/architecture/notes-list.md:
  "One screen, several destinations": "Only Notes with nothing selected
  lets the pop through." Trap "A PopScope that cannot pop keeps the
  drawer open" ends "On Notes the scope can pop and the framework
  closes the drawer" — false on the phone.
```

Flutter 3.41.9, what decides who takes back on Android:

```yaml
setFrameworkHandlesBack: >-
  sent by WidgetsApp for every NavigationNotification
  (widgets/app.dart:1440-1450), over SystemChannels.platform as
  'SystemNavigator.setFrameworkHandlesBack'. false = Android handles
  back itself; on the first route that finishes the activity.
ModalRoute notification: >-
  canHandlePop = popDisposition == doNotPop (routes.dart:2137-2146);
  sent when a PopEntry's canPopNotifier changes, on registration and on
  didPopNext. Not on changedInternalState (routes.dart:2224), which is
  all a drawer's LocalHistoryEntry triggers (routes.dart:882-896).
Navigator notification: >-
  canHandlePop = canPop() || route blocks pop (navigator.dart:3724-3734),
  only on a history change; canPop() is true on a second route, which
  is why the host-route harness hides the fault.
once back reaches Flutter: >-
  commitBackGesture with no predictive transition falls back to
  handlePopRoute (widgets/binding.dart:1018-1027) -> maybePop ->
  PopScope doNotPop -> onPopInvokedWithResult(false) -> _stepBack.
```

Probe run in preparation (removed): the screen as the first route,
drawer opened by its button — today nothing is sent on opening (the
last value stays `false`); with `canPop` false while the drawer is
open, `true` is sent on opening and `false` after back closed it.

## Implementation Strategy

`canPop` also requires the drawer to be shut. The screen learns the
drawer's state from `Scaffold.onDrawerChanged`, which it already
handles. Changing `canPop` changes the `PopScope`'s notifier, which is
what makes the route send a fresh `NavigationNotification`, so the
framework tells Android it handles back while the drawer is open and
stops once it closes. `_stepBack` is unchanged: back with the drawer
open reaches it and it closes the drawer first, as on Archive today.

Defaults, each open to veto:

```yaml
V1 where the drawer's state lives:
  default: >-
    a ValueNotifier<bool> on the state, set in onDrawerChanged, and a
    ValueListenableBuilder around the PopScope with the rest of the
    screen passed as its child — a local single value (mobile/CLAUDE.md),
    and opening the drawer rebuilds the scope, not the list.
  instead: a bool field and setState — one line shorter; rebuilds the
    whole screen, list included, on each open and close.
V2 what the test observes:
  default: >-
    the platform message — the last
    'SystemNavigator.setFrameworkHandlesBack' the app sent over
    SystemChannels.platform, with the screen as MaterialApp.home and
    the lifecycle resumed (WidgetsApp sends nothing while it is null).
    It is the answer Android acts on, and the probe showed it red today.
  instead: read PopScope.canPop off the widget tree — shorter, but it
    tests the fix's shape, not what Android hears, and would pass a fix
    that set canPop without the notification reaching the platform.
V3 the doc:
  default: >-
    a new trap beside the existing one, "A drawer on the first route
    leaves back with Android while the PopScope can pop", bound to
    notes_list_screen.dart and notes_list_back_test.dart; the existing
    trap's last two sentences corrected; the rule's sentence in
    "One screen, several destinations" names the drawer.
  instead: fold both into one trap — fewer headings, but two different
    mechanisms (maybePop's order vs the platform's decision) under one
    claim.
V4 where the tests go:
  default: a second group in notes_list_back_test.dart, "what Android
    is told", pumping the screen as the first route; the existing
    handlePopRoute tests and their host stay as they are.
```

Rejected: overriding `MaterialApp.onNavigationNotification` to send
`true` whenever any route has local history — global, and it would
make every drawer anywhere the app's business at the root. Reading
`_scaffoldKey.currentState!.isDrawerOpen` in `build` — the scaffold is
a child, so its state is last frame's and nothing rebuilds the scope
when it changes.

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  the drawer's open state, fed by onDrawerChanged, in canPop; disposed
  with the screen; _stepBack's doc comment names why canPop watches the
  drawer
mobile/test/notes/list/notes_list_back_test.dart:
  the new group over the screen as the first route
mobile/doc/architecture/notes-list.md:
  the rule's sentence, the new trap, the old trap's ending
```

## Task Checklist

1. Baseline: the done gate below, before the first edit.
2. Write the new tests; see them red on today's code where claimed.
3. Change the screen.
4. Tests green; the doc; the gate.

Tests to add, as claims (the executor designs them):

```yaml
- on Notes, opening the drawer tells Android the app handles back,
  and back closes the drawer, leaves Notes showing and tells Android
  it no longer does (red today on the first half)
- on Archive, Trash and a label view the app handles back with the
  drawer open, and after back closes it the destination still shows
  and the app still handles back
- on Notes with a selection open, the app handles back with the drawer
  shut (B095's case, unchanged)
- on Notes with the drawer shut and nothing selected, back leaves the
  screen: SystemNavigator.pop, since the screen is the first route
```

## Boundaries

```yaml
- _stepBack's order (drawer, selection, destination) and its use of
  _scaffoldKey stay as they are; B057 will add a batch edge to the
  same handler.
- onDrawerChanged keeps reading the labels on open; the drawer state is
  set beside it, not instead.
- The existing tests in notes_list_back_test.dart, and _Host, are not
  rewritten or moved to the first route.
- NotesDrawer (widgets/notes_drawer.dart) is untouched: its tiles close
  the drawer with Navigator.pop, which does not consult the PopScope.
- main.dart, MaterialApp and onNavigationNotification are untouched;
  no framework behaviour is overridden.
- No new dependency; no change to AndroidManifest.xml.
- frontend/ is read-only.
```

## Definition of done

```sh
cd mobile && fvm dart format .                  # changes no file
cd mobile && fvm flutter analyze                # No issues found
cd mobile && fvm flutter test                   # all green
grep -n "setFrameworkHandlesBack" mobile/test/notes/list/notes_list_back_test.dart   # the new group's reads
grep -n "onDrawerChanged" -A 3 mobile/lib/notes/list/notes_list_screen.dart          # sets the drawer state and reads labels
cairn context mobile/lib/notes/list/notes_list_screen.dart   # lists the new trap
```

- Acceptance criteria in `10-description.md`, each checked.
- The first new test is red against 6a34cb1 for the claim marked red.
- A mutation: `canPop` without the drawer term turns the Notes test red.
- Device steps for the maintainer in `50-result.md`: `B095` steps 4, 5
  and 7, and on Notes the predictive-back preview shows "back to home"
  only with the drawer shut.

## Risks

```yaml
- claim: the drawer's state is never set after the screen is gone.
  why: >-
    DrawerController closes on dispose and calls back into the Scaffold;
    a notifier disposed first would throw. Would show as an exception
    in a test that leaves the screen with the drawer open.
- claim: a drawer dragged open by the edge swipe counts as open.
  why: >-
    onDrawerChanged fires at the half-way mark of a drag, not on the
    button alone; a test that opens by the button only would miss a
    drag that never fires it.
- claim: the lifecycle state set for the platform-message tests does
  not leak into the other tests in the file.
```
