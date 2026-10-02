# Plan: B063 — keep one stray tap on the connect screen from making a new account

Prepared at main ff4cfbc8 (2026-09-27). The maintainer chose **both
shapes**: the form is anchored so nothing moves when the keyboard opens,
and `Create a new account instead` asks one question before
`CreateAccount` is sent. Everything marked *default* below is the
preparer's pick and is open to veto; nothing else is.

## Open to veto

| # | Question | Default | Alternative(s) | Why the default |
|---|---|---|---|---|
| V1 | Where the column sits | **Top-anchored always** (keyboard open or closed) | Centred while the keyboard is closed, pinned where it was when it opens (`resizeToAvoidBottomInset: false`, a full-height `minHeight` box and a bottom inset of `viewInsets.bottom`) | A centred column also jumps when `Test connection` answers: the join form appears under it and the whole column re-centres: the address field goes from y 1182 to y 768 on the emulator when the form appears, with the keyboard possibly still up. Top-anchoring stops both moves with one mechanism; the pinned-centre variant stops only the keyboard's and costs a hand-computed inset. Google's own sign-in forms are top-anchored; Keep has no in-app account creation to compare |
| V2 | The question's words | Title **"Create a new account?"**; body **"This makes a new, empty account on this server and joins this device to it. An account cannot be removed from the app. To sync the notes you already have, cancel and enter your account's API key."**; actions **Cancel** / **Create account** | a shorter body without the "cannot be removed" sentence | The body says what is made, what it costs (no delete until `F102`, v4) and what the person probably wanted instead, in the order they need it. "Create account", not "Create", so the golden path and a screen reader find one control by an unambiguous name |
| V3 | The dialog's shape | The auth slice's existing confirm shape: `AlertDialog(scrollable: true)`, `TextButton` Cancel, `FilledButton` action; dismissal (barrier, back) answers **no**; no button autofocused, so a hardware Enter answers nothing | Swap the emphasis (Cancel filled) | It is the shape `account_screen.dart` and `devices_screen.dart` already ask with; a question that looks unlike its siblings is a question people read as an error |
| V4 | Which helper it reuses | **Extract** the auth slice's two identical private `_confirm`s (`account_screen.dart:215-238`, `devices_screen.dart:177-200`) into one `lib/auth/widgets/confirm_step.dart` (`Future<bool> confirmStep(context, {title, message, action})`), used by all three screens with their words unchanged | (b) a third private copy in `connect_screen.dart`, left for `T063` | There is **no project-wide yes/no helper**: `T063` (backlog, v2.1) is the task that makes one, and the three notes-side copies it names (`confirm_trash.dart`, `confirm_delete_forever.dart`, `confirm_label_delete.dart`) sit in slices `auth` may not reach (`mobile/doc/slices/auth/meta.yml`: `core` only). One auth helper is the reuse this slice can have; `T063` then folds one auth copy, not three |
| V5 | Two taps before the dialog is up | A flag set before the `await` (the `_leaving` shape `auth.md` documents for the kit dialog and sign-out) so a second tap opens no second question | rely on the barrier alone | The barrier is a frame late: both taps can land before the route is built, and two "yes" answers would be two accounts |

No ADR is touched and none is needed: the change is a screen's layout
and one question in front of an existing command (ADR-0038/P001 leave
pixels and input to the shell). Nothing is held for the maintainer.

## Emulator after (how preparation left it)

On the golden path's account again, on the dcb097b APK, `adb reverse
tcp:8080 tcp:8080` in place, `show_ime_with_hard_keyboard` back to 0.
To rejoin after the device step: server `http://10.0.2.2:8080`, the
golden path account's kit under *Accounts* in
`{keepclone}/screenshots/phone-checks-dcb097b.md`.

## Analysis

```yaml
connect_screen.dart (ff4cfbc8):
  build 227-294: Scaffold > Center > SingleChildScrollView(padding 24)
    > ConstrainedBox(maxWidth 420) > Column(mainAxisSize.min)
  _joinForm 298-344: banner, API key, secret, Connect (BusyButton),
    Join the account just created (while _keyOfTheNewAccount != null),
    keys-back repair (_keysAreMissing), and at 337-343
    TextButton "Create a new account instead" -> _createAccount
  _createAccount 141-149: CreateAccount then Enrol, no question
why_it_moves: >-
  the keyboard shrinks the Scaffold body (resizeToAvoidBottomInset);
  Center re-centres the scroll view in the smaller viewport, and once
  the content is taller than it the scroll view fills it and the column
  starts at its top: every control moves up at once
the_old_client: frontend/lib/auth/presentation/login_screen.dart - the
  same Center > SingleChildScrollView (206-208) and the same one-tap
  create (124-139, 277-282); it showed the kit dialog after creation
kit_after_creation_here: >-
  offer_recovery_kit.dart, from the open phase (the core raises
  PhaseChanged before the screen could ask). Unchanged by this task;
  it is how the old client's "kit after create" survives
tests: mobile/test/auth/connect_screen_test.dart (the _pump fake answers
  CreateAccount with accountCreated whatever registrationOpen says);
  mobile/test/auth/no_secret_is_rendered_test.dart:54 taps create
hand_run_check: mobile/tool/golden_path_check.py:620 taps
  CREATE_ACCOUNT and goes straight to _save_the_kit
docs: mobile/doc/architecture/auth.md - the SC "what routes on what"
  ("Create a new account = CreateAccount then Enrol") and the refusal
  table's "Enrol refuses after CreateAccount" row
```

## The rendering (made in preparation)

Frames in `{keepclone}/screenshots/B063-ff4cfbc`, all
on emulator-5554 (1080x2400, Gboard docked):

```text
before-keyboard-closed.png   main as it is (the dcb097b APK; mobile/lib
                             is identical at ff4cfbc8), join form up
before-keyboard-open.png     the same, API key field tapped
after-keyboard-closed.png    throwaway build: SafeArea >
                             SingleChildScrollView(padding 24) >
                             Align(topCenter) > the same ConstrainedBox
after-keyboard-open.png      the same, API key field tapped
after-recovery-field-focused.png  the same, recovery field tapped with
                             the keyboard up
```

What they show, in device pixels:

| control | before, closed | before, open | after, closed | after, open |
|---|---|---|---|---|
| API key field | y 1152-1320 | y 780-948 | about y 940-1080 | unchanged |
| Recovery field | y 1368-1596 | y 996-1224 | about y 1150-1300 | unchanged |
| Create a new account instead | y 1812-1956 | **y 1440-1503** | about y 1610-1690 | under the keyboard (top edge about y 1500), unchanged |

The "before" figures are the accessibility tree's bounds (`uiautomator
dump`); the "after" ones are read off the frames.

Before: opening the keyboard moves every control 372 px up, and `Create
a new account instead` lands on y 1440-1503 — inside the band where the
recovery field was drawn a moment earlier (1368-1596). That is the
second orphan account, reproduced by geometry. After: the keyboard
covers the lower part of the form and nothing visible moves; the
recovery field is tapped where it is drawn and focuses. The throwaway
change was a debug x86_64 build (`cargo ndk -t x86_64` into jniLibs on
the shared warm target, `fvm flutter build apk --debug
--target-platform android-x64`), discarded afterwards; no confirmation
dialog was in it.

The emulator's keyboard: Gboard floats a toolbar and sends no inset
while `adb shell input text` or the emulator's host keyboard is in
use. The docked frames were taken after Gboard → Physical keyboard →
*Show on-screen keyboard* was switched on, and with taps only. The
executor's device step needs the same (see *Device step*).

## Implementation strategy

1. **Anchor the column (V1).** `Scaffold(body: SafeArea(child:
   SingleChildScrollView(padding: EdgeInsets.all(24), child:
   Align(alignment: Alignment.topCenter, child: ConstrainedBox(...)))))`.
   The scroll offset stays 0 when the viewport shrinks, so a control
   above the keyboard's top edge keeps its position; a control below it
   is covered, not moved. `SafeArea` because the heading now starts at
   the top and would otherwise sit under the status bar (the centred
   column never reached it). `Align` rather than `Center` inside the
   scroll view so the intent reads; either shrink-wraps vertically
   under unbounded height.
   The one move left is Flutter's own: a focused field the keyboard
   would cover is scrolled just into view (`EditableText`'s
   `showOnScreen`). That moves the form only when the person tapped a
   field that is about to be hidden, and it moves it so that field sits
   right above the keyboard. Accepted, and said in the doc.
2. **One question before `CreateAccount` (V2, V3, V5).**
   `_createAccount` asks through `confirmStep` first; `false` returns
   with nothing sent and every field kept; `true` runs the existing
   ladder unchanged. A `_asking` flag set before the `await` makes a
   second tap a no-op while the question is up. The existing guards
   stay: the control is disabled while `_busy`, and gone while
   `_keyOfTheNewAccount != null`.
3. **The shared helper (V4).** `lib/auth/widgets/confirm_step.dart`
   holds the dialog the two auth screens had; their `_confirm` methods
   are deleted and each call site passes the same title, message and
   action it passed before. `scrollable: true` replaces
   `account_screen`'s hand-made `SingleChildScrollView` content (same
   behaviour) and gives `devices_screen`'s dialog the scrolling it
   lacked at a large font (`B058`'s concern, in passing).
4. **The fake refuses what the core refuses.** In
   `connect_screen_test.dart`'s `_pump`, `CreateAccount` answers
   `Refused(Failure.registrationClosed())` when the described server
   has registration closed, as the core relays the server's refusal.
5. **The golden path answers the question.**
   `golden_path_check.py`: after `tap_labelled(device, CREATE_ACCOUNT)`,
   wait for the question and tap its action (a new constant beside
   `CREATE_ACCOUNT`, the same way `TRASH_QUESTION` is handled at
   970-977). Without it the script stops at the dialog.

Rejected on the way:

- **Moving the create control elsewhere** (above the fields, into an
  overflow menu): not asked for, and with the layout still and a
  question in front, it guards against nothing left.
- **A stronger question only when the API key field is filled**: two
  wordings for one act; the one question already names the key.
- **Waiting for `T063`'s app-wide helper**: `T063` is v2.1 and B063
  is v2.0; the auth helper is the input `T063` then folds.

## Files to modify

| file | why |
|---|---|
| `mobile/lib/auth/connect_screen.dart` | the anchored layout; the question in `_createAccount`; the `_asking` guard; a class comment line on why the column is top-anchored |
| `mobile/lib/auth/widgets/confirm_step.dart` (new) | the auth slice's one yes/no question |
| `mobile/lib/auth/account_screen.dart` | `_confirm` removed, `confirmStep` called with the same words |
| `mobile/lib/auth/devices_screen.dart` | the same |
| `mobile/test/auth/connect_screen_test.dart` | the new tests; existing create tests confirm first; the fake refuses create when registration is closed |
| `mobile/test/auth/no_secret_is_rendered_test.dart` | its create step answers the question |
| `mobile/tool/golden_path_check.py` | answers the question after the create tap |
| `mobile/doc/architecture/auth.md` | the SC line for create; a short section: the connect screen is top-anchored and why (the claim as a heading), and that create asks first |
| `mobile/doc/slices/auth/auth.md` | `widgets/` line names the question |

## Task checklist

1. Baseline: `cd mobile && fvm flutter analyze` and `fvm flutter test`
   at the branch point; record counts.
2. `confirm_step.dart`; move `account_screen` and `devices_screen` onto
   it; their existing tests pass unchanged.
3. Anchor the connect screen's column.
4. The question and the `_asking` guard in `_createAccount`.
5. Tests (claims below), then update the existing create tests and
   `no_secret_is_rendered_test.dart` to confirm.
6. The fake's `RegistrationClosed` refusal.
7. `golden_path_check.py` answers the question.
8. Docs (`auth.md` architecture and slice page).
9. Format, analyze, test; the device step; `50-result.md` with frames.

## Tests: what has to be proven

Widget tests in `mobile/test/auth/connect_screen_test.dart`, on the
shared `FakeCoreClient`, named after behaviour:

- a tap on `Create a new account instead` asks, and sends no
  `CreateAccount` while the question is up
- answering the question's action sends exactly one `CreateAccount`,
  then `Enrol` with its key (the existing ladder assertions hold)
- Cancel sends nothing and keeps every field as typed
- dismissing the question (tapping outside it, or back) sends nothing
- two taps on the create control before a frame open one question, and
  one "yes" makes one account
- opening the keyboard moves no control of the join form: each
  control's position with a bottom view inset of a phone keyboard's
  height equals its position with none (the executor picks the inset
  and the controls; the claim is "none moves", not "the first one
  stays")
- a tap at the recovery field's position after the keyboard opened
  focuses that field and sends nothing
- the account and devices screens' questions say what they said before
  (their existing tests are the proof; none of their assertions change)

## Device step (for 50-result.md)

On emulator-5554 with a build of the branch; Gboard docked (Gboard
settings → Physical keyboard → *Show on-screen keyboard* on; type with
taps or accept that `adb shell input text` floats the keyboard again).
Sign out first if the emulator is on an account; afterwards restore it
as this plan's *Emulator after* says.

1. Connect screen, address `http://10.0.2.2:8080`, Test connection.
   Frame, keyboard closed.
2. Tap the API key field. Frame: nothing moved against frame 1.
3. Tap where the recovery field is drawn. It focuses; no dialog; no
   account (the server's account count is unchanged, or simply: the
   screen is still the connect screen).
4. Close the keyboard, tap `Create a new account instead`: the
   question. Cancel: nothing happens. Frame of the question.
5. Tap it again and answer `Create account`: the device joins a new
   account and the kit offer follows (unchanged). This does make one
   account on the shared stack, which is the point of the step.
6. The golden path with `--skip-build` on this build passes (it makes
   its own account, as it always has, and starts with `pm clear`: rejoin
   the emulator to the golden path's account afterwards).

## Boundaries

- **Only the files in *Files to modify*.** In `account_screen.dart`
  and `devices_screen.dart` the one change is `_confirm` → `confirmStep`
  with the same three strings; no other line of either moves.
- **`_createAccount`'s ladder is not changed**: `CreateAccount`, then
  `Enrol` with the minted key, `_keyOfTheNewAccount` held across a
  refused second leg, `Join the account just created`, and the create
  control hidden while that key is held. The question goes in front of
  it, not into it.
- **Registration closed still offers no create control**, and the
  banner's two sentences do not change.
- **`offer_recovery_kit.dart`, `recovery_kit_dialog.dart` and
  `show_recovery_kit.dart` are not touched**: the kit after creation is
  the open phase's, as it is today.
- **No new state outside the screen**: the question is asked every
  time; nothing remembers an answer.
- **No shared helper outside `lib/auth/`**, and none of the notes-side
  confirm dialogs is touched: that is `T063`.
- **No change to `SecretField`, `BusyButton` or the cleartext caution.**
- **`frontend/` is read, never edited.** No ADR, no core change.

## Definition of done

```sh
cd mobile && fvm dart format .                        # no changes left
cd mobile && fvm flutter analyze                      # No issues found
cd mobile && fvm flutter test                         # all green
grep -rn "Future<bool> _confirm" mobile/lib/auth/     # returns nothing
grep -rln "confirmStep(" mobile/lib/auth/             # connect, account and devices screens, plus its own file
grep -n "Center(" mobile/lib/auth/connect_screen.dart # returns nothing
grep -n "Create account" mobile/tool/golden_path_check.py  # the question's action is answered
```

Plus the device step above, with frames in `50-result.md`, and
`python3 tool/golden_path_check.py --skip-build` passing on the
emulator.

## Risks

- **The flag outlives a gone screen**: the phase can move while the
  question is up (another device cannot, but a sign-out cannot either;
  still, re-check `mounted` after the `await` as `auth.md` requires).
  A test that pumps a different home under an open question shows it.
- **`showOnScreen` scroll on a short phone or in landscape**: a
  focused field near the bottom is scrolled into view, which is a move.
  It happens to the field the finger just tapped, not under the next
  tap; the device step in landscape would show whether a create
  control ever lands in a field's old place. If it does, it is a
  finding, not a silent accept.
- **The golden path's label match**: `named()` must find
  `Create account` on the dialog's button and not confuse it with the
  trigger; if it matches by substring, pick a constant that does not
  collide.
- **`B058`** (fit the auth screens at font 2.0 in landscape) touches
  the same file; whichever lands second keeps the anchored column.
