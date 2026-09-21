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
