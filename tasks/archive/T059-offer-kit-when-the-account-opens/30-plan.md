# Plan - T059: ask about the recovery kit when the account opens

Read at main `17dc452d`. Line numbers are left out on purpose: search
for the symbol.

## Open to veto

Prepared under a lead; the maintainer has not read these. Each is a
default; strike any.

```yaml
V1 the question belongs to one opening of the account. Each opening
   asks at most once; "Not now" holds until the account closes or the
   app is closed (today: until the app is closed, whichever account).
   Rejected: once per run of the app (a second account opened in the
   same run is never asked about its own kit).
V2 a dismissal (Back, a tap outside) and a settings read that did not
   answer both wait for the next opening. Rejected: asking again later
   in the same opening (needs a timer or a resume hook; the settings
   screen's standing kit row is already the way back in between).
V3 nothing is stored. The route keeps what it needs in memory; the
   core's recoveryKitSaved stays the only remembered fact. Rejected:
   "Not now" kept by the core (account-bound, would stop the question
   at every later cold start, against notes-list.md's reasoning that a
   second cold start asking again is the right side to err on);
   "Not now" in the keystore as a device preference (it is about the
   account, and would survive a sign-out into another account).
V4 the opening is detected where _phase is assigned in _PhaseRouteState:
   one place every assignment goes through, comparing the phase before
   and after. Rejected: a widget around the open phase whose initState
   asks (its life follows its place in the tree, so a re-keyed or moved
   subtree would ask again); a listener on core events alone (a cold
   start learns the phase from the start's reply, not from an event).
V5 offerRecoveryKitOnce loses its guard and is renamed offerRecoveryKit:
   each call asks. Rejected: keeping the name (it would claim a "once"
   the function no longer keeps).
```

No signal: no ADR binds the question's timing; the words, the dialogs
and the ask-before-mint order do not move.

## Analysis

```text
SD  today, open phase
PhaseRoute.build ──▶ _open() ──▶ _offerTheKit() ──▶ (after the frame)
  offerRecoveryKitOnce ── _offeredThisProcess || _offerInFlight ? stop
                       └─ settings read ─▶ unsaved ─▶ question
```

- Every build of `_PhaseRouteState` in the open phase starts an offer.
  Builds happen on each `setState` there, and on every rebuild of
  `MaterialApp`: `NavigatorState.didUpdateWidget` calls
  `changedExternalState` on each route, whose `_forceRebuildPage` drops
  the cached page and rebuilds `PhaseRoute` (pinned SDK 3.41.9). The
  theme mode is one such rebuild; a locale change is another, through
  the localizations lookup `showDialog` makes on the route's context.
- `_offeredThisProcess` is set by an answer and never reset;
  `_offerInFlight` covers the time from the call to the end of the
  dialogs. A dismissal or a refused settings read sets neither, so the
  next redraw asks.
- `_phase` is assigned in `_attempt` (a start's reply) and `_followed`
  (`PhaseChanged`). `stillOpen` is `_phase is Phase_Open`.
- The offer's own tests (`test/auth/offer_recovery_kit_test.dart`)
  stand in for the route with a button that calls the function, and
  prove the "once" rules by calling it twice. Five test files call
  `resetRecoveryKitOffer` in `setUp`.

## Implementation strategy

```text
SD  after
_attempt / _followed ──▶ one assignment of _phase
   was not open, now open ──▶ (after the frame) offerRecoveryKit(
                                stillOpen: this opening is current)
build() draws; it starts nothing
```

- The "once" moves from `lib/auth/` into the route. The opening itself
  is the once: there is one move into open per opening, so no flag is
  needed to stop a second question.
- `stillOpen` answers whether the opening the question was asked for is
  still the current one, not whether some opening is. Without the
  in-flight flag, an offer from an opening that ended could otherwise
  land in the next one beside that opening's own question.
- `offerRecoveryKit` keeps everything else: the settings read, the
  saved check, ask before mint, the two dialogs, the checks before each
  dialog.
- The "once" claims leave the function's tests and are proven through
  `PhaseRoute` (or `KeepcloneApp` where a theme change is the redraw),
  which is the boundary that now keeps them. The function's tests keep
  the per-call claims.

## Files to modify

```yaml
mobile/lib/main.dart:
  the opening detected at the assignment of _phase; the offer started
  there and not from _open(); stillOpen per opening
mobile/lib/auth/offer_recovery_kit.dart:
  no flags, no resetRecoveryKitOffer, renamed offerRecoveryKit; its doc
  comment's "Once per process" part says the caller decides when
mobile/test/auth/offer_recovery_kit_test.dart:
  keeps per-call claims; drops the reset and the once-claims
mobile/test/phase_route_test.dart (and theme_mode_test.dart if the
  theme redraw is driven there):
  the once-claims, through the route
mobile/test/auth/largest_font_sideways_test.dart,
mobile/test/auth/no_secret_is_rendered_test.dart,
mobile/test/theme_mode_test.dart:
  drop setUp(resetRecoveryKitOffer); the rename
mobile/doc/architecture/notes-list.md "Where the recovery kit is
  offered from": once per opening; Not now, a dismissal and a refused
  read wait for the next opening; the second-draw paragraph replaced
mobile/doc/architecture/settings.md "The kit row stands ...": "asks once
  per process"
mobile/doc/slices/app/app.md: the kit-offer paragraph under "Leaving
  the open phase ..." (the check is per opening); a trap for the rebuild
```

## Task checklist

1. Check the assumptions below against the tree.
2. Write the first test before the change and see it fail: after the
   question is dismissed, a theme change from Settings asks nothing.
   If it passes on today's code, the SDK reading above is wrong: log it,
   and drive the redraw some other way that does reach `build`.
3. Detect the opening in `_PhaseRouteState`; start the offer there;
   remove it from `_open()`.
4. Strip the flags and the reset from `offer_recovery_kit.dart`; rename.
5. Tests, each proving one claim (the executor picks how):
   - redraws of the open phase with no phase change ask nothing, both
     while the first settings read is held and after a dismissal
   - an open phase reached by both the start's reply and an event asks
     once
   - after "Not now", a dismissal or a refused settings read, nothing
     is asked in that opening, and the next opening asks
   - an account that closes and opens again in the same run is asked
     again, including after "Not now"
   - a settings reply for an opening that has ended shows nothing, even
     once the account has opened again
   - the per-call claims that stay: saved kit not asked, nothing minted
     before yes, yes mints once, a refused mint says so, the question
     closes when the account is dropped
   - no test file needs a reset between tests
6. Write the trap in `mobile/doc/slices/app/app.md`, under the claim
   that a `MaterialApp` rebuild rebuilds the home route, bound to
   `mobile/lib/main.dart` (`doc/architecture/traps/schema.yml`).
7. Fix the three docs and the function's doc comment.
8. Run the product checks.

## Boundaries

- The question's words, the two dialogs (`_AskFirst`,
  `_CouldNotBeMade`), the kit dialog and the order "ask, then mint" do
  not change.
- No new stored state: no core command, no keystore key.
- `_closeWhatIsOverTheNotes` and its place before the phase moves, the
  start retries (`_startTryingAgainAlone`, `_pauses`) and the
  `SyncRunning` wrapping in `_open()` do not change.
- `show_recovery_kit.dart` and the settings screen's kit row are not
  touched: they are a different way to the kit.
- `no_secret_is_rendered_test.dart` loses only its reset line. Adding a
  scenario that renders the question and "could not be made" in the
  no-secret walk is `T060`'s.
- `open_notes_view.dart` is `B052`'s. `frontend/` is not touched.
- No new dependency, and no new edge in `mobile/doc/slices/app/meta.yml`.

## Definition of done

Product checks:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No step needs a phone or the emulator.

Assumptions about the tree:

- `_phase` is assigned only in `_attempt` and `_followed`.
- `offerRecoveryKitOnce` is called from `main.dart`,
  `offer_recovery_kit_test.dart` and `largest_font_sideways_test.dart`
  only.
- `resetRecoveryKitOffer` is called in `setUp` of exactly five files:
  `offer_recovery_kit_test`, `largest_font_sideways_test`,
  `no_secret_is_rendered_test`, `phase_route_test`, `theme_mode_test`.
- "once per process" about the offer is written only in
  `offer_recovery_kit.dart`, `notes-list.md` and `settings.md`.
- A theme change rebuilds `PhaseRoute` (checklist step 2 confirms).

## Risks

- Asking from the start's reply, before the open phase is first drawn,
  could push the question before the list is under it. Asking after the
  frame, as today, avoids it; a test that the question sits over the
  notes list after a cold start shows it.
- `F154` (ready) also edits `main.dart`, in the settings wiring. The
  second to land rebases; the two changes do not meet.
- `T060` adds a scenario to `no_secret_is_rendered_test.dart`. If it
  lands first it may call `resetRecoveryKitOffer`; this task then
  removes that call too.
