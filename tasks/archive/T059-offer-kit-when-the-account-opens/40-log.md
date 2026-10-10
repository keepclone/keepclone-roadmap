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

## Review round 1 - reviewer, 2026-10-10

Read at `26afb82b`, base `17dc452d` (`git merge-base main HEAD`), in
the reviewer's own worktree. Exit: **accept**.

### Gates, run

```yaml
fvm dart format .:     248 files, 0 changed
fvm flutter analyze:   No issues found
fvm flutter test:      +2149, All tests passed
cairn arch check:      no findings
cairn context mobile/lib/main.dart:
  lists "A `MaterialApp` rebuild rebuilds the home route's page"
```

### Mutations, each run on the kit tests, then restored

```yaml
offer started from build (_open), not from _settle:
  red: 6 - theme_mode_test "a theme change after the kit question was
       dismissed asks nothing"; phase_route_test "is asked once while
       redraws come before ...", "an open phase announced again ...",
       and "after Not now / a dismissal / a settings read that did not
       answer, a redraw of the open phase asks nothing"
_settle counts every assignment of open as an opening:
  red: 1 - "an open phase announced again after the start settled it
       asks nothing more"
stillOpen answers "is the phase open" instead of "is this opening
current":
  red: 1 - "a reply for an opening that ended shows nothing, even once
       the account has opened again" (found 2 questions)
own probe, _opening not cleared on a move out of open:
  red: 1 - the existing "the server dropping an open account as it
       answers the kit asked for, shows nothing over the sentence"
```

### The executor's base runs, re-run on base lib files

```yaml
"after a dismissal, a redraw of the open phase asks nothing":
  fails on base (question found once), as the log says
"after a dismissal, the next opening asks again":
  passes on base, a guard, as the log says
theme_mode_test "a theme change after the kit question was dismissed
asks nothing":
  fails on base at its last line (line 88, the question over Settings)
```

### Six cases, derived from main.dart at the tip

```yaml
cold start into an open account:
  _attempt -> _settle(open) from null is an opening; the offer starts
  after the frame; asked once, over the notes list. A PhaseChanged(open)
  as well is not a second opening
Back dismissal, then a theme change in Settings:
  the theme change only rebuilds; _settle is not called; not asked
sign out, then sign in to another account in the same run:
  the move out pops the question and clears _opening; the move into
  open is a new opening; asked once for the new account, over the list
core restart through a not-open phase and back:
  same as above: the old question is popped, the new opening asks once
settings read that gets no answer:
  refused: nothing asked until the next opening. Held and answered
  later in the same opening: asked then, over whatever screen is on
  top (finding 1)
kit already saved:
  recoveryKitSaved stops it before any dialog; never asked
```

### Criteria

```yaml
asked on the opening and from nothing else; a redraw asks nothing:
  shown. Mutation 1 goes red in 6 tests
each opening asks at most once; the next opening asks again, another
account in the same run included:
  shown. Mutation 2 goes red; the "next opening" tests pass at the tip
a question for an ended opening is never shown:
  shown. Mutation 3 goes red
no offer state outside a widget; no reset:
  shown. No hit for resetRecoveryKitOffer, offerRecoveryKitOnce,
  _offeredThisProcess or _offerInFlight under mobile/ at the tip
docs that said "once per process" say what holds now:
  shown. The only "once per process" left is app_logging.dart (the
  root logger). notes-list.md, settings.md, auth.md and app.md are true
  at the tip; no history narration in the added lines
analyze and test clean:
  shown, by the gates above
```

Boundaries: held. `_AskFirst`, `_CouldNotBeMade`, the kit dialog and
"ask, then mint" are unchanged; nothing is stored;
`_closeWhatIsOverTheNotes`, the start retries and `SyncRunning` are
unchanged; `show_recovery_kit.dart`, the settings row and
`open_notes_view.dart` are untouched; `no_secret_is_rendered_test.dart`
loses its reset line and the import only that line used; `meta.yml`
changes only the `why:` prose of the `auth` edge. V1 to V5 hold.

### Findings

```yaml
1 (low, already on base, outside the criteria):
  what: >
    When the offer's settings read answers late and the person has
    opened Settings from the drawer meanwhile, the question is shown
    over the settings screen. stillOpen is still true, since the
    opening has not ended.
  shown_by: >
    a probe test (removed afterwards) holding only the offer's Settings
    read, opening Settings, then letting it through: "question over
    Settings: 1". The same probe on the base lib files prints the same.
    It needs a settings read slower than a tap on the drawer and one on
    Settings.
2 (nit): mobile/doc/architecture/settings.md line 152 is 93 characters;
  the paragraph was not rewrapped. meta.yml's edited `why:` lines wrap
  short ("the\n dialog needs a secret\n crossing").
```

Noticed: `mobile/doc/slices/auth/auth.md`'s file table does not list
`offer_recovery_kit.dart` (already so on base).
- 2026-10-10 lead: review round 1 at 26afb82b, exit accept, 3 findings (low, on the base too: the question can appear over Settings when the offer's settings read answers after the person opened Settings; nit: a 93-character line in settings.md and uneven wrapping in meta.yml; noticed: auth.md's file table misses offer_recovery_kit.dart). The first is in the task's own file with the reviewer's probe as its test, so it is folded in; one executor round. No RFC. The reviewer ran the gates, four mutations, base runs and a probe in its worktree.
- 2026-10-10 executor: review round 1 answered; branch rebased onto main `4e846639` with no conflict; the change folded into the one commit, now `8565fdec`.
  - Finding 1, fixed: `offerRecoveryKit` asks the question only when the host's route is on top (`ModalRoute.isCurrentOf`) at the moment the read answers. Otherwise the question waits for the next opening, and Settings shows the kit row first. The lead allowed dropping or deferring; I chose dropping because deferring needs a hook on the route coming back on top, while V2 already says a missed question waits for the next opening. The check is in the offer and not in `main.dart`, because it gates only the question: after `Show the kit` a key is minted and the kit dialog must still show. The test "a settings read that answers once Settings is open asks nothing over it" (phase_route_test) fails at the tip `26afb82b` (question found over Settings) and passes now. `notes-list.md` and the function's doc comment say so.
  - Finding 2, fixed: settings.md paragraph and meta.yml `why:` rewrapped.
  - Noticed, fixed: auth.md's file table lists `offer_recovery_kit.dart`.
  - Gates at `8565fdec`: format 0 changed, analyze clean, test +2172 all passed, arch check no findings.
- 2026-10-10 reviewer, review round 2 at `8565fdec`: exit **accept**. Gates run: `fvm flutter test` +2172 all passed, `cairn arch check` no findings. The new test "a settings read that answers once Settings is open asks nothing over it" fails with round 1's offer file (`26afb82b`: question found over Settings) and passes at the tip. The six cases hold under the new rule: a cold start and a new sign-in ask over the list, because the move out of open pops every route and the connect and opening screens leave none on top; a late read with something on top now waits for the next opening. A probe (removed afterwards) tapped `Show the kit`, pushed a screen while `RecoveryKit` was held, then let it through: the kit showed. The same probe fails if the route check is added before the kit dialog. One low finding: no committed test guards that half, because the committed kit tests all pass with that check added. Findings 2 and 3 of round 1 are fixed as stated.
- 2026-10-10 lead: review round 2 at 8565fdec, exit accept, 1 low (no committed test guards that the kit still shows after "Show the kit" when another screen is on top; the reviewer's temporary test did). Folded in: one more executor round for that test. No RFC.
- 2026-10-10 executor: review round 2 answered; the commit is now `779840c8`, still on `4e846639`. I added "the kit asked for still shows once a screen is opened over the host" to `test/auth/offer_recovery_kit_test.dart`, not to the route tests as asked. The route always passes the real secret crossing, which needs the native core to reveal the kit, so a route test cannot render the kit dialog. The offer's own tests inject a fake crossing, and the offer is where the route check lives. The test holds the mint, taps `Show the kit`, pushes a page over the host, then lets the mint through and expects `I have saved this`. It passes at the tip. With `ModalRoute.isCurrentOf(context) == false` added before `showRecoveryKitDialog`, it is the one red test among the offer and route tests; the line is now removed again. Gates: format 0 changed, analyze clean, test +2173 all passed.
- 2026-10-10 reviewer, review round 3 at `779840c8`: exit **accept**. `git diff 8565fdec 779840c8` changes only `test/auth/offer_recovery_kit_test.dart`: the new test, a `through:` option on `_pump`, and the import. The test has the same shape as my round 2 probe: hold the mint, tap `Show the kit`, push a page over the host, let the mint through, expect the kit. `fvm flutter test test/auth/offer_recovery_kit_test.dart` gives +9, all passed. With the route check added before `showRecoveryKitDialog`, the file gives 8 passed and 1 failed, and the one failure is this test; restored afterwards. Nit: the test asserts neither that the page is on top nor that the mint is held before the release, so only that mutation run shows the push takes effect.
- 2026-10-10 lead: review round 3 at 779840c8, exit accept, 0 findings (1 nit: the guard test does not itself assert the screen is on top; the mutation run shows it). No RFC.
- 2026-10-10 lead: rebased onto 25aa3341 in agent1, no conflict, tip d212fdda; analyze, format and fvm flutter test run again (2173 passed, 0 failed), cairn arch check clean. Accepted.
