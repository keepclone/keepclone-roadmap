# Result: B063

## Commit

Two commits on `fix/B063-ask-before-making-an-account`, base ff4cfbc8,
tip ed6bec4d:

```text
refactor(auth): ask the slice's yes-or-no questions with one dialog

The account and devices screens each held the same private confirm
dialog. The connect screen is about to ask one too, and a third copy
is one more for T063 to fold; the slice now has one, with the same
words at every call site. The devices screen's question gains the
scrolling the account screen's already had.
```

```text
fix(auth): keep one stray tap on the connect screen from making an account

The column was centred, so opening the keyboard moved every control
up at once and put the create control where the recovery field had
just been drawn: a tap meant for the field made an account, empty and
impossible to remove from the app. The column now hangs from the top
and nothing moves, and the create control asks once before it sends
CreateAccount. A second tap before the question is drawn asks nothing.
The golden path answers the question.

Closes B063
```

## Summary

Both shapes the maintainer chose, with every veto default (V1-V5) as
written:

- The connect screen's column is top-anchored (`SafeArea >
  SingleChildScrollView(padding 24) > Align(topCenter) >
  ConstrainedBox(420)`): opening the keyboard or the join form
  appearing moves no control; a control under the keyboard is covered.
- `Create a new account instead` asks "Create a new account?" with the
  V2 words; only `Create account` sends `CreateAccount`. Cancel, the
  barrier and back send nothing and keep every field. An `_asking` flag
  set before the dialog is built makes a same-frame second tap a no-op.
  The create ladder behind the yes is unchanged.
- The auth slice's two private `_confirm`s became one
  `widgets/confirm_step.dart`, used by the connect, account and devices
  screens; the account and devices screens pass the words they passed
  before.

Where to look: `_createAccount` / `_askForANewAccount` and `build()` in
`connect_screen.dart`, and the two layout tests.

## Changes

| file | now |
|---|---|
| `mobile/lib/auth/widgets/confirm_step.dart` (new) | the slice's one yes-or-no question: `AlertDialog(scrollable: true)`, Cancel / a filled action, dismissal is no |
| `mobile/lib/auth/connect_screen.dart` | top-anchored column; the question and the `_asking` guard in front of the create ladder; class comment says why the column hangs from the top |
| `mobile/lib/auth/account_screen.dart`, `devices_screen.dart` | `_confirm` removed; `confirmStep` with the same three strings |
| `mobile/test/auth/connect_screen_test.dart` | ten new tests (below); the four existing create tests answer the question; `_pump` takes a `Failure? createAccount` the fake refuses `CreateAccount` with |
| `mobile/test/auth/no_secret_is_rendered_test.dart` | the create step answers the question, and the walk checks the question too |
| `mobile/tool/golden_path_check.py` | closes the keyboard, taps create, waits for "Create a new account?", taps `Create account` |
| `mobile/doc/architecture/auth.md` | the SC line for create; a trap section "A centred column moves every control when the keyboard opens" bound to `connect_screen.dart`; a section "Making an account asks first" |
| `mobile/doc/slices/auth/auth.md` | `widgets/` names the question |

## Tests

```yaml
baseline_ff4cfbc8:
  analyze: No issues found
  test: 1635 passed
tip_ed6bec4d:
  format: 0 files changed
  analyze: No issues found
  test: 1645 passed (+10), none failed
red_at_base: >-
  with ff4cfbc8's connect_screen.dart in place, 13 tests of
  connect_screen_test.dart fail - the nine new ones and the four create
  tests that answer the question; the keyboard test fails on position,
  the recovery-field test on focus
guard_is_load_bearing: >-
  with the `_asking` check removed, "two taps before a frame ask once,
  and yes makes one account" fails alone; with the `finally` no longer
  resetting `_asking`, the Cancel test and the refused-create test fail
plan_greps:
  "Future<bool> _confirm" in lib/auth: nothing
  "confirmStep(": account, connect, devices screens and confirm_step.dart
  "Center(" in connect_screen.dart: nothing
  "Create account" in golden_path_check.py: CONFIRM_CREATE
cairn_arch_check: no findings beyond the ten pre-existing core notices
```

The ten new widget tests, `connect_screen_test.dart`:

- one tap asks, and sends nothing while the question is up
- answering yes sends exactly one CreateAccount
- Cancel sends nothing, keeps every field, and asks again
- a create the server refuses says so, and asks again (the server
  answered open, then refused with `RegistrationClosed`: the sentence,
  every field kept, no `Enrol`)
- tapping outside the question sends nothing
- going back from the question sends nothing
- two taps before a frame ask once, and yes makes one account
- a yes that lands after the screen has gone sends nothing
- opening the keyboard moves no control (1080x2400 at 2.625, a 336 dp
  inset; heading, address, banner, API key, secret, connect and create
  all compared)
- a tap where the recovery field was drawn focuses it

"a new account is created and then joined with its key" now asserts
the exact order `ServerInfo, CreateAccount, Enrol`. The account and
devices screens' tests pass unchanged.

### Emulator (emulator-5554, a debug x86_64 build of f9e7ba46)

Round 2 changed only tests and a doc, so the build and its frames still
stand for ed6bec4d's code.

Frames in `{keepclone}/screenshots/B063-ff4cfbc`.
Gboard docked (`show_ime_with_hard_keyboard` 1) for steps 1-5, set back
to 0 afterwards.

| step | frame | result |
|---|---|---|
| 0 | `step-0-sign-out-question.png` | signing out through the UI: the account screen's question, now `confirmStep`, reads as before |
| 1 | `step-1-keyboard-closed.png` | address `http://10.0.2.2:8080`, Test connection; the form hangs from the top. API key y 916-1084, recovery 1132-1360, connect 1408-1552, create 1576-1720 |
| 2 | `step-2-keyboard-open.png` | API key tapped, keyboard docked: API key 916-1084, recovery 1132-1360, connect top 1408 — **nothing moved**; the create control is under the keyboard |
| 3 | `step-3-recovery-field-focused.png` | two letters typed into the API key by tapping keys, then a tap on the recovery field: it has focus, no dialog, still the connect screen |
| 4 | `step-4-the-question.png`, `step-4-after-cancel.png` | keyboard closed, create tapped: the question with the V2 words. Cancel: back on the form, API key still filled, nothing sent |
| 5 | `step-5-joined-kit-offer.png`, `step-5-the-kit.png`, `step-5-on-the-new-account.png` | create again, `Create account`: the device joined a new account and the kit offer followed, unchanged |

The account step 5 made on the shared stack (to join it later):

```text
Server:        http://10.0.2.2:8080
API key:       [redacted]
Recovery code: [redacted]
```

(read from the kit's accessibility text, not the frame, so 0 and O are
exact.)

Golden path: `python3 tool/golden_path_check.py --device emulator-5554
--skip-build --server-url http://10.0.2.2:8080` on this build —
**GOLDEN PATH: ALL CHECKS PASSED**, including "Creating an account:
account created, this device enrolled, the kit marked saved" through
the question. It made its own account, as it always does.

Emulator end state: the dcb097b APK reinstalled, app data cleared,
joined to the golden-path account (API key `kc_77h9…`, recovery code
`63H7-…`), list up and "Everything is synced"
(`end-state-golden-path-account.png`); `adb reverse tcp:8080 tcp:8080`
in place; `show_ime_with_hard_keyboard` 0.

## Documentation

`mobile/doc/architecture/auth.md` carries the claim as a trap heading
bound to `connect_screen.dart` (a centred column moves every control
when the keyboard opens), why the column hangs from the top, the one
move Flutter still makes (a focused field scrolled into view), and that
making an account asks first. The slice page names the question. No
ADR; nothing in `frontend/`.

## Follow-up

Findings, not folded in:

1. **After Cancel, the keyboard comes back over the create control.**
   The dialog hands focus back to the field that had it (step 4: the
   recovery field, keyboard up again), so a second go at `Create a new
   account instead` needs the keyboard closed first. Nothing moves and
   nothing is sent; it is a small extra step, and Material's default
   focus restoration.
2. **Landscape not walked on the device.** The plan's Risk (a focused
   field scrolled into view in landscape putting a control in a field's
   old place) was not checked on the emulator; the widget tests cover
   portrait only. `B058` touches the same screen at a large font in
   landscape.
