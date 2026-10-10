# Result - T059

## Commit

```text
fix(auth): ask about the recovery kit when the account opens

The question "Save your recovery kit?" was started from the open
phase's build, so every redraw tried to ask again and two app-wide
flags were all that stopped a second question. A theme change after a
dismissal asked again over Settings, and an account opened after an
answer in the same run was never asked about its own kit.

The route now starts the question where the phase moves into open,
once per opening, and hands it a check that this opening is still the
current one. The flags and the test reset are gone, and the function
is offerRecoveryKit: each call asks; the caller decides when.

Closes T059
```

Tip: `d212fdda (the lead's rebase of 779840c8 onto 25aa3341, no conflict; analyze, format and the suite run again by the lead: 2173 passed)` on `fix/T059-offer-kit-when-the-account-opens`, one
commit on main `4e846639`.

Under the lead: the lead's brief took over `roady task start`,
`roady task review` and the commit (made on the task branch with the
maintainer's permission passed on by the lead).

## Summary

`PhaseRoute` (`mobile/lib/main.dart`) routes every assignment of
`_phase` through one method, `_settle`. A move from any phase into
open is an opening: it makes a new opening token and starts the kit
offer after the frame. A move out clears the token. `build` no longer
starts anything. The offer's `stillOpen` asks whether its own opening
is still the current one, so a late reply shows nothing even after the
account has opened again.

`offer_recovery_kit.dart` loses `_offeredThisProcess`, `_offerInFlight`
and `resetRecoveryKitOffer`; `offerRecoveryKitOnce` becomes
`offerRecoveryKit`. The words, the two dialogs and "ask, then mint" are
unchanged. The "once" claims moved from the function's tests to the
route's.

Folded in from review round 1: the question is asked only while the
host's route is on top at the moment the settings read answers;
otherwise it waits for the next opening. Before this, a late read could
put the question over Settings.

Where to look first: `_settle` and `_offerTheKit` in `main.dart`, then
the group "the recovery kit question" in `test/phase_route_test.dart`.

The veto rows V1 to V5 in `30-plan.md` were applied as written.

## Acceptance Criteria

```yaml
asked when the account opens, from nothing else; a redraw asks nothing:
  pass
  evidence:
    - theme_mode_test "a theme change after the kit question was
      dismissed asks nothing": fails on 17dc452d (question found again
      over Settings), passes now
    - phase_route_test "an open phase announced again after the start
      settled it asks nothing more": fails on base, passes now
    - phase_route_test "after a dismissal / after a settings read that
      did not answer, a redraw of the open phase asks nothing": fail on
      base, pass now
    - phase_route_test "the open phase offers a kit the account has not
      saved" (cold start) now also finds the notes list under the
      question
    - main.dart: _open() no longer calls the offer; _settle is the one
      caller
each opening asks at most once; the next opening asks again, another
account in the same run included:
  pass
  evidence:
    - "is asked once while redraws come before the first settings read
      answers": passes on base and now (a guard; it fails if the offer
      is started from build with no flag)
    - "after Not now / a dismissal / a settings read that did not
      answer, the next opening asks again": the Not now case fails on
      base (the old flag kept the answer for the whole run), all three
      pass now. The next opening is a server sign-out then a sign-in in
      the same run
a question for an opening that has ended is never shown:
  pass
  evidence:
    - "a reply for an opening that ended shows nothing, even once the
      account has opened again": opening A's settings read is held, the
      account closes and opens again, B's question shows, then A's
      reply lands and still one question is shown. Fails on base: the
      old in-flight flag skipped B's question entirely
    - the existing "as it answers the kit asked for, shows nothing over
      the sentence" still passes
    - "a settings read that answers once Settings is open asks nothing
      over it": the offer's read is held, Settings is opened from the
      drawer, then the read answers. Fails at 26afb82b (question over
      Settings), passes now
no offer state outside a widget; no test needs a reset:
  pass
  evidence:
    - grep for resetRecoveryKitOffer and offerRecoveryKitOnce over
      mobile/ finds nothing
    - the five test files have no setUp reset and pass in one run
the docs that said "once per process" say what holds now:
  pass
  evidence:
    - grep -i "once per process" over mobile/lib and mobile/doc finds
      only app_logging.dart, which is about the root logger
    - notes-list.md, settings.md, auth.md, app.md, the function's doc
      comment and the app -> auth edge prose in meta.yml rewritten
analyze and test clean:
  pass
  evidence: see Tests
```

## Changes

```yaml
mobile/lib/main.dart:
  _settle(): the one place _phase moves; a move into open makes a new
  _opening and starts the offer; a move out clears it. _offerTheKit
  takes the opening and passes identical(_opening, opening) as
  stillOpen. _open() only draws
mobile/lib/auth/offer_recovery_kit.dart:
  offerRecoveryKit, no module state; the question only while the
  host's route is on top (ModalRoute.isCurrentOf); the mint and show
  split into _mintAndShow; the doc comment says the caller decides when
mobile/test/phase_route_test.dart:
  group "the recovery kit question" (10 tests, through KeepcloneApp
  where a theme change is the redraw); _openAccount can refuse Settings
  on demand; _openFromTheDrawer opens any drawer entry; no reset
mobile/test/theme_mode_test.dart:
  the dismissal-then-theme-change test; _core takes kitSaved; no reset
mobile/test/auth/offer_recovery_kit_test.dart:
  per-call claims only (asked, nothing minted before yes, yes mints
  once, Not now and a dismissal mint nothing, saved kit not asked, a
  refused read asks nothing, a refused mint says so, the kit asked for
  still shows once a screen is opened over the host); no reset. The
  last one goes red if the route check is put before the kit dialog
mobile/test/auth/largest_font_sideways_test.dart: rename, no reset
mobile/test/auth/no_secret_is_rendered_test.dart: reset line removed
mobile/doc/slices/app/app.md:
  trap "A `MaterialApp` rebuild rebuilds the home route's page", bound
  to mobile/lib/main.dart; the offer paragraph under "Leaving the open
  phase ..." says the check is per opening
mobile/doc/architecture/notes-list.md: "Where the recovery kit is
  offered from" - once per opening, what ends it, nothing stored
mobile/doc/architecture/settings.md: the kit row's sentence
mobile/doc/architecture/auth.md: "once per opening"
mobile/doc/slices/app/meta.yml: the why prose of the auth edge only
mobile/doc/slices/auth/auth.md: offer_recovery_kit.dart in the file
  table
```

## Tests

```yaml
at:                       779840c8, rebased on 4e846639
fvm dart format .:        0 changed
fvm flutter analyze:      No issues found
fvm flutter test:         2173 passed, 0 failed
cairn arch check:         no findings
base runs:                each new route test alone on the base lib
                          files; 5 fail at their claim, 4 pass as
                          guards (40-log.md lists them)
device:                   none; the plan names no device step
```

## Documentation

Updated: the trap in `app.md` (`cairn context mobile/lib/main.dart`
now lists it), `notes-list.md`, `settings.md`, `auth.md`, the edge
prose in `app/meta.yml`, and the doc comments of `offerRecoveryKit`,
`_settle`, `_opening` and `_offerTheKit`.

Left alone: the plan's claim that a locale change also rebuilds the
route was not run, so the trap does not state it.

## Follow-up

None filed. `T060` (backlog) adds the question to the no-secret walk;
it no longer needs a reset.

## Noticed

- Folded in: the question could appear over Settings when its settings
  read answered late (review round 1, finding 1; on the base too).
- Folded in: `mobile/doc/slices/auth/auth.md`'s file table now lists
  `offer_recovery_kit.dart`.
