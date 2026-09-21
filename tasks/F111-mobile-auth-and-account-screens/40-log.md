# Log — F111

Branch `feat/F111-mobile-auth-and-account-screens` (worktree
`agent-a2b9ca06c44b35a90`), cut from `c1af3be` by sha.

## The baseline, before the first edit

Every line of the done gate, run at `c1af3be`:

```yaml
cd mobile && fvm flutter analyze:        No issues found!
cd mobile && fvm flutter test:           All tests passed! (168)
cd mobile && fvm dart format .:          Formatted 59 files (0 changed)
cairn arch check | grep "mobile/" | wc:  0

grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l:   1
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l:     1
grep -rn "minApiVersion <\|apiVersion <\|apiVersion >" …:        0
grep -c "Two slices" mobile/doc/slices/README.md:                1
git status --porcelain <the untouched paths> | wc -l:            0
```

## What was built, in the order it was committed

Each of these was green — analyze, the slice's tests, and the
registry — before the next began.

```yaml
beb0124  server_address.dart and its table; secret_crossing.dart;
         widgets/secret_field.dart, refusal_text.dart, busy_button.dart;
         the auth slice's meta.yml, auth.md and architecture/auth.md
b358471  connect_screen.dart and its 20 tests
5613bf4  account, passphrase and devices screens, the kit dialog, and
         their tests; opening_screen.dart and its tests
0034653  main.dart's phase map, phase_route_test.dart, the app slice's
         one new edge, the two index fixes
466010b  the self-review fixes below
```

## Proving each secrets claim can fail

For every claim, the production line was broken, the test run, and the
**assertion** — never a compile error — seen red. The line was restored
before the next.

### Every property of a secret field is pinned

`test/auth/secret_field_test.dart`

```text
smartQuotesType: disabled -> enabled
  Expected: <SmartQuotesType.disabled>
  Actual: <SmartQuotesType.enabled>
  Which: is not equal
  00:01 +2 -1: revealing a secret field does not re-enable smart quotes [E]

enableIMEPersonalizedLearning: false -> true
  Expected: false
  Actual: <true>
  00:00 +1 -1: a secret field keeps the keyboard out of what was typed [E]

autofillHints: const <String>[] -> [AutofillHints.password]
  Expected: an empty iterable
  Actual: ['password']
  Which: is not empty
  00:01 +1 -1: a secret field keeps the keyboard out of what was typed [E]

autocorrect: false -> true
  Expected: <false>
  Actual: <true>
  Which: is not equal
  00:01 +1 -1: a secret field keeps the keyboard out of what was typed [E]

obscureText: _hidden -> false
  Expected: true
  Actual: <false>
  00:00 +0 -1: a secret field starts obscured and reveals on the eye [E]
```

### A typed secret crosses once, and the controller is empty after

`test/auth/connect_screen_test.dart`

```text
the two controller.clear() calls in _joined() removed
  Expected: an empty string
  Actual: 'kc_1'
  Which: is not empty
  00:01 +7 -1: joining an account a typed secret crosses once, and the
               fields are emptied [E]

a second crossing added for the same typed secret
  Expected: ['kc_1', 'secret']
  Actual: ['kc_1', 'secret', 'secret']
  Which: has more elements than expected
  00:01 +7 -1: joining an account a typed secret crosses once, and the
               fields are emptied [E]
```

### The kit is recorded as saved only when the person says so

`test/auth/account_screen_test.dart`

```text
markRecoveryKitSaved() removed from the dialog
  Expected: a List<Command> that:
  Actual: [Command.settings(),
  Which: does not contain <Command.markRecoveryKitSaved()>
  00:01 +10 -1: … recorded as saved when the person says they saved it [E]
  00:02 +10 -2: … recorded as saved when it is copied out [E]
```

### The kit's plaintext does not outlive its dialog

```text
navigator.pop(true) removed
  Expected: no matching candidates
  Actual: _TextContainingWidgetFinder:<Found 1 widget with text containing
  Which: means one was found but none were expected
  00:01 +9 -1: the recovery kit does not outlive the dialog that showed it [E]
```

### Nothing generated is rendered, on any screen of the unit

`test/auth/no_secret_is_rendered_test.dart` walks every screen with a
handle whose `toString()` **is** the plaintext and a `Failure` carrying
it as its message, and asserts no `Text` or `SelectableText` holds it —
then, as its own control, asserts the revealed kit dialog does.

```text
the opening screen's sentence replaced by '$refused'
  Expected: a String that:
  Actual: 'CoreRefused(Failure.internal(message: correct-horse-battery-staple))'
  Which: is a value that:
  00:01 +1 -1: the opening screen renders nothing the core handed it [E]

the created account's api key interpolated into the connect screen's line
  Expected: a String that:
  Actual: 'correct-horse-battery-staple'
  Which: is a value that:
  00:01 +0 -1: the connect screen renders nothing the core handed it [E]
```

## What the gate-then-write search found

Looked for the F113 shape — state that moved between an `await` and a
write — in every `State` of the slice and in `main.dart`.

```yaml
found and fixed, a real defect:
  devices_screen.dart's rename disposed the dialog's TextEditingController
  as soon as showDialog answered, while the closing animation was still
  building the field. It threw "A TextEditingController was used after
  being disposed" and took three tests down with it. The controller now
  belongs to a small _NameADevice widget that disposes it with itself.

found and fixed, a latent one:
  connect_screen and passphrase_screen read their controllers *inside*
  the closure that awaits the crossing — so a State disposed mid-flight
  would have been read after its controllers were. Every field is now
  read before the first await.

checked and already right:
  every await in the slice is followed by a `mounted` check before a
  setState, a controller write or a navigation; every ScaffoldMessenger
  and Navigator used after an await is captured before it. The kit
  dialog re-checks `mounted` between revealing and drawing.
```

## Where a test had to be told about the platform

`Clipboard.setData` has no handler in a widget test, so the future it
answers never completed and the `MarkRecoveryKitSaved` behind it never
ran. The account screen's test installs a mock handler on
`SystemChannels.platform`, which also lets it assert what was copied.

## The by-hand list

Not run: this machine has no phone attached and the unit builds no APK.
It is carried into `50-result.md` as the maintainer's.

## Where this executor stopped

Nowhere short: every checklist item is done and the gate is green. Two
things were deliberately **not** built, both reported in `50-result.md`
and in the hand-back — the account screen's server row (no command
answers the account's base URL, and adding one is `api.rs`), and the
kit dialog shown once right after a just-created account opens (it needs
a host on `Phase.open`, which is `F112`'s).

## The close

```yaml
pre-squash tip:  466010b90ada4155b75fc03a51b2bcb6d03014e1
squashed onto:   c1af3be1f559c2083c38c82fcb69a3e391dcae6d
```

# After the review

Accept with follow-ups, nine items, all folded into the same one
commit. Pre-fix tip: `098b973afe496f56664e64be2fced9e0708e419c`.

Each fix has a test, and each test was run against the broken line —
never a compile error, always the assertion.

## R1 · the kit dialog could pop twice

`_leaving`, set before the first `await`, checked at the top of the
handler **and** used to disable both actions.

`account_screen_test` "a second tap while it is saving does not pop the
screen" — the test's own clipboard handler holds the first tap open, so
it is genuinely in flight when the second lands.

```text
the flag removed from the guard AND from both onPressed
  Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Devices and keys": []>
  Which: means none were found but one was expected
  00:02 +14 -1: the recovery kit a second tap while it is saving does not
                pop the screen [E]
```

Removing **either** half alone leaves the test green: the guard catches
what the disabled button lets through, and the other way round. That is
defence in depth, and the mutation above is the one that shows the
defect the review described.

## R2 · three handlers caught only `CoreRefused`

`_putTheKeysBack`, `_showTheKit` and `_keyForANewDevice` now catch
`Object` and say one fixed sentence (`nothingChanged`, in
`refusal_text.dart`, which renders nothing generated). The mutation
narrows the catch to `FormatException`: it keeps compiling, and
`CoreUnavailable` escapes exactly as it did before the fix.

```text
account_screen.dart, the kit row
  The following CoreUnavailable was thrown running a test:
  Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "That did not work…
  00:02 +16 -1: the recovery kit a core that is not there says so, and the
                row works again [E]

account_screen.dart, the keys-back row
  The following CoreUnavailable was thrown running a test:
  00:01 +4 -1: a server that has lost the account keys a core that is not
               there says so, and the row works again [E]

devices_screen.dart, the key for a new device
  The following CoreUnavailable was thrown running a test:
  00:01 +7 -1: the keys that add a device a core that is not there says so,
               and the button works [E]
```

Each of the three tests taps again afterwards and expects a second
command, so "the row is not dead" is asserted rather than assumed.

## R3 · a crossing that throws left the dialog hanging

`_reveal` catches, and the dialog becomes a sentence and a `Close`.

```text
the catch narrowed to FormatException
  The following StateError was thrown running a test:
  Expected: exactly one matching candidate
  Actual: … with text containing could not be opened: []
  00:02 +15 -1: the recovery kit a kit that will not open says so, and
                closes [E]
```

The test also asserts the thrown message ("the crossing is shut") is
**not** on screen.

## R4 · "nothing was changed" was untrue after CreateAccount

The screen keeps the key it was handed — a `SecretString`, never
rendered — says what is true, and offers `Join the account just
created`, which sends `Enrol` alone. `Create a new account instead` is
withdrawn until the join lands, so no second tap can leave a second
empty account.

```text
the second-leg sentence replaced by the plain refusal
  Expected: exactly one matching candidate
  Actual: … with text containing Your account was made on …
  00:02 +20 -1: an account made but not joined says what is true: the
                account exists, the join did not [E]
```

Three tests: the sentence; the retry (one `CreateAccount`, two
`Enrol`s, the second carrying the same handle, and `kc_minted` rendered
nowhere); and that no second account can be made meanwhile.

## R5 · sign out had no in-flight guard

Guarded with `_busy`, the same shape as the other actions, and
`account_screen_test` "two taps ask once".

**The mutation stayed green, and the honest reason is that a widget
test cannot show this one**: `showDialog` pushes its route
synchronously, so the second tap is absorbed by the modal barrier
whatever the code does. The guard is kept because it makes the tile
behave like every other action here, not because a test drove it.

## R6 · the reminder never said a key had been minted

One line in the reminder branch; the devices screen's own dialog
deliberately does not repeat it.

```text
the sentence replaced by 'Keep it safe.'
  Expected: exactly one matching candidate
  Actual: … containing A fresh key was made for …
  00:02 +13 -1: the recovery kit says a key was made for it, and what that
                means [E]

the branch widened to every purpose
  Expected: no matching candidates
  Actual: <Found 1 widget with text containing A fresh key was made>
  00:01 +6 -1: the keys that add a device a key for another device does not
               talk about fresh keys [E]
```

## R7 · the probe rendered a refusal

`main.dart`'s one expression, and the walk test now covers the probe.

```text
'$about: $went' put back
  Expected: a String that:
  Actual: 'write a note: CoreRefused(Failure.internal(message:
           correct-horse-battery-staple))'
  00:04 +8 -1: the probe on the open phase renders nothing either [E]
```

## R8 · the unpinned claims

**(a) the walk refuses on every screen.** Connect, devices and account
each have a refused walk of their own now, and the file's comment says
what it covers and what it does not.

```text
devices_screen's default branch made to interpolate the failure
  Expected: a String that:
  Actual: 'Could not read the list: Failure.internal(message:
           correct-horse-battery-staple)'
  00:04 +5 -1: a refused devices list renders nothing the core handed it [E]
```

**(b) a command cannot be sent twice.** The test's crossing holds the
command open, so the second tap lands after a frame has disabled the
button.

```text
BusyButton's `onPressed: busy ? null : onPressed` -> `onPressed`
  connect:     Expected: ['kc_1']       Actual: ['kc_1', 'kc_1']
               00:06 +23 -1: a command in flight cannot be sent twice by
                             tapping twice [E]
  passphrase:  Expected: ['old one']    Actual: ['old one', 'old one']
               00:02 +7 -1: a change in flight cannot be sent twice [E]
```

**(c) a screen disposed mid-await writes nothing.**

```text
the `mounted` gate dropped from ConnectScreen._joined
  setState() called after dispose(): _ConnectScreenState#d2bf0
  (lifecycle state: defunct, not mounted)
  00:03 +24 -1: a command in flight writes nothing into a screen that has
                gone [E]
```

**(d) the controllers are cleared on leave.** The test takes the
controller off the built `TextField` — a public property of a widget it
found in the tree — unmounts the screen, and reads it.

```text
clear() dropped from dispose()
  Expected: an empty string
  Actual: 'kc_1'
  Which: is not empty
  00:03 +25 -1: a field is emptied when the screen goes [E]
```

## R9 · the address classifier's false positives

`.local` (mDNS, RFC 6762), `fc00::/7` and a trailing dot are local:
nine rows added to the table, and three counter-examples beside them
(`fbff::1`, `notes.localdomain`, `local.example.com`) so the new cases
cannot pass by being too generous. A bare `notes.example.com` stays
`unusable`; the follow-up is named in `50-result.md`.

## What the fixes cost elsewhere

`mobile/doc/architecture/auth.md` gains a second `trap:` block — "One
pop, ever" — and rows for the two-leg refusal and for a core that is
not there. `cairn context mobile/lib/auth/recovery_kit_dialog.dart`
hands both traps to the next reader.

## The gate, again

```yaml
cd mobile && fvm flutter analyze:   No issues found!
cd mobile && fvm flutter test:      All tests passed! (298; 269 before)
cd mobile && fvm dart format .:     Formatted 78 files (0 changed)
cairn arch check | grep "mobile/":  0
the nine narrow greps:              1, 1, 1, 0, 0, 0, 1, 0, 0 — as before
```

## The close, again

```yaml
pre-fix tip:  098b973afe496f56664e64be2fced9e0708e419c
folded onto:  c1af3be1f559c2083c38c82fcb69a3e391dcae6d
```
