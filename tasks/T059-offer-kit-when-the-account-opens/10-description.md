# Offer the recovery kit once when the account opens, not on every redraw

# Abstract

The question "Save your recovery kit?" is started from the main
screen's drawing code, so every redraw of the open account tries to ask
it again, and only two app-wide flags stop a second question. A person
who closes the question with Back and then changes the theme in
Settings is asked again over the settings screen, and a person who
answered it and then signs in to another account in the same run is
never asked about that account's kit.

# Context

```yaml
mobile/lib/main.dart  (read at 17dc452d)
  build():                Phase_Open() => _open()
  _open():                calls _offerTheKit() on every draw
  _offerTheKit():         schedules offerRecoveryKitOnce after the frame
  _attempt(), _followed(): the two places _phase is assigned
mobile/lib/auth/offer_recovery_kit.dart
  offerRecoveryKitOnce:   returns at once while _offeredThisProcess or
                          _offerInFlight is set - two module-level flags
  resetRecoveryKitOffer:  clears them; five test files call it in setUp
flutter 3.41.9 (the pin), widgets/navigator.dart, NavigatorState
  .didUpdateWidget:       calls changedExternalState on every route, and
widgets/routes.dart, _ModalScopeState._forceRebuildPage:
                          drops the cached page, so a MaterialApp rebuild
                          (the theme mode) rebuilds PhaseRoute
```

`F112` met one race here and fixed it with the second flag, with a test
that two draws while the settings read is in flight ask once. The flags
work for one account in one run. What remains is that the question is
wired to a redraw rather than to the event it is about - the account
opening - so its correctness rests on state outside the widget, and any
redraw puts it back in play. The theme change above is such a redraw
today: `KeepcloneApp` rebuilds `MaterialApp` from the theme choice, and
the pinned SDK then rebuilds the home route's page. That is read from
the SDK source and not yet run; the first test of the plan shows it.

Google Keep has no recovery kit and no one-time question of this kind.
The nearest Android convention is the one-time question on arrival (a
notification-permission request, a backup offer): it is asked on the
event that brings the person to the screen, and a rotation or a theme
change that redraws the screen does not ask it again.

Decided (defaults under a lead, listed in `30-plan.md` "Open to veto"):

- An opening of the account is what the question belongs to. Each
  opening asks at most once; an answer, a dismissal or a settings read
  that did not answer all mean no further question until the account
  opens again (next cold start, or a sign-in in the same run).
- Nothing about the question is stored: not in the core, not in the
  keystore. The route keeps what it needs in memory.

# Goal

The question is asked once because the account opened, not because two
flags stopped it.

# Acceptance Criteria

- The question is asked when the account opens - a start that finds it
  open, or a move into the open phase - and from nothing else. Drawing
  the open phase again without a phase change asks nothing.
- Each opening asks at most once. After an answer, a dismissal, or a
  settings read that did not answer, the next question comes with the
  next opening, including the opening of another account in the same
  run.
- A question for an opening that has ended is never shown, even once
  the account has opened again.
- No offer state is kept outside a widget: the module-level flags and
  `resetRecoveryKitOffer` are gone, and no test needs a reset.
- The docs that say "once per process" say what holds now.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review and re-review - `_offerTheKit()` is a side effect in
  `build()`, and `_open()` is what makes the double-offer race reachable
- `mobile/lib/main.dart`: `_open`, `_offerTheKit`, `build`
- `mobile/lib/auth/offer_recovery_kit.dart`: `offerRecoveryKitOnce`,
  `_offeredThisProcess`, `_offerInFlight`
- the pinned SDK: `NavigatorState.didUpdateWidget` calling
  `changedExternalState`, and `_ModalScopeState._forceRebuildPage`
