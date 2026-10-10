# Cover the recovery kit's two dialogs in the test that no secret is shown

# Abstract

A test checks that no screen ever shows a secret, but none of its
scenarios reaches the two recovery kit dialogs that could show one. Both
are safe today because their text is fixed, but the test would not catch
a later change that puts an error's text into them.

# Context

```yaml
# read at d212fdda (after T059); search for the symbol
mobile/test/auth/no_secret_is_rendered_test.dart:
  every open-phase scenario passes kitSaved: true, or refusing: true
  (which refuses the settings read too, so nothing is asked)
  _core(): the default is kitSaved: false, and no scenario uses it
  together with an open phase and a settings read that answers
mobile/lib/auth/offer_recovery_kit.dart:
  offerRecoveryKit: if (settings.account.recoveryKitSaved) return;
  _AskFirst ("Save your recovery kit?") and _CouldNotBeMade ("could
  not be made") - the two dialogs
mobile/lib/main.dart:
  _settle starts the offer once per opening of the account (T059)
```

Both dialogs are safe today by inspection: their text is const and
nothing interpolates a failure into it. The walk exists to catch the
day somebody does, and it cannot, because these widgets are never built
while it runs.

Only "could not be made" has a refusal on its path: the mint
(`RecoveryKit`) refused. The question has none, because a refused
settings read asks nothing. For the question the walk proves that it
reads the question's words while it is on screen.

# Goal

The walk covers the screens it is meant to cover.

# Acceptance Criteria

- A scenario opens the phase with the kit unsaved and a settings read
  that answers, so both dialogs are rendered inside the poisoned-text
  walk, and each is shown to be on screen when it is checked.
- The walk fails if the refused mint's text is put into "could not be
  made", and fails if the poisoned text is put into the question.
- The file's header comment names both dialogs among what it walks.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s re-review — the offer's two dialogs are not in the
  no-secret walk
- `mobile/test/auth/no_secret_is_rendered_test.dart`: the open-phase
  scenarios and `_core()`
- `mobile/lib/auth/offer_recovery_kit.dart`: `offerRecoveryKit`,
  `_AskFirst`, `_CouldNotBeMade`
