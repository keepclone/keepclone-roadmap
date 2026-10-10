# Log - T059

## Execution

Branch `fix/T059-offer-kit-when-the-account-opens`, cut from main
`17dc452d`. Under a lead: the lead's brief takes over `roady task start`,
`roady task review` and the commit (permission given for keepclone).

### The plan's assumptions, checked at 17dc452d

```yaml
"_phase is assigned only in _attempt and _followed":
  held: grep "_phase = " finds main.dart's two setState lines only
"offerRecoveryKitOnce is called from main.dart, offer_recovery_kit_test
 and largest_font_sideways_test only":
  held: grep over lib, test, tool
"resetRecoveryKitOffer in setUp of exactly five files":
  held: offer_recovery_kit_test, largest_font_sideways_test,
        no_secret_is_rendered_test, phase_route_test, theme_mode_test
"'once per process' about the offer only in offer_recovery_kit.dart,
 notes-list.md and settings.md":
  held: the other hits (app_logging.dart, doc/toolbox.md) are about the
        root logger and the core's session, not the offer
"a theme change rebuilds PhaseRoute":
  held: step 2's test fails on 17dc452d at its last line - the question
        is found again over Settings after a dismissal and a switch to
        Dark (output in the scratch file T059-step2-base.txt)
```

### What the plan did not say

- The opening is an `Object` held in `_opening`, made new on each move
  into open and cleared on any move out. `stillOpen` compares identity
  with the one its offer was started for. A counter would do the same;
  an object needs no "is it still open" second check.
- Files the plan's list missed, each made false by the change:
  `mobile/doc/architecture/auth.md` ("offers the kit once") and the
  `why:` prose of the `app -> auth` edge in
  `mobile/doc/slices/app/meta.yml` ("one-shot kit offer"). The edge
  itself and its ports are unchanged.
- The plan's analysis says a locale change also rebuilds the route. Not
  run here, so the trap in `app.md` claims only the theme-mode rebuild,
  which a test drives.
- A route test pumped through the shared harness never rebuilds
  `MaterialApp`, so the redraw tests pump `KeepcloneApp` and change its
  `ThemeChoice`. With every `Settings` read held, the list spins, so
  those tests pump fixed frames instead of settling.

### Base runs of the new route tests

Each new test in `phase_route_test.dart` was run alone on the base
`main.dart` and `offer_recovery_kit.dart` (one test per process, so the
old module flags start clear). Five fail on base at their claim; four
pass there, and are kept as guards of what already held:

```yaml
fail on base:
  - an open phase announced again after the start settled it asks
    nothing more
  - after Not now, the next opening asks again        # V1 changes this
  - after a dismissal, a redraw of the open phase asks nothing
  - after a settings read that did not answer, a redraw asks nothing
  - a reply for an opening that ended shows nothing, even once the
    account has opened again   # fails at "question B is shown"
pass on base (guards):
  - is asked once while redraws come before the first settings read
    answers            # the old in-flight flag held this
  - after Not now, a redraw asks nothing
  - after a dismissal, the next opening asks again
  - after a settings read that did not answer, the next opening asks
```
