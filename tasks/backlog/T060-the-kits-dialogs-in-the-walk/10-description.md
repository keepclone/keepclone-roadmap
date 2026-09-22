# Walk the kit's two dialogs in the no-secret test

# Abstract

Every scenario in the no-secret walk either says the kit is already
saved or refuses the settings read, so the two dialogs that could show
a secret are never on screen while the walk is looking.

# Context

```yaml
mobile/test/auth/no_secret_is_rendered_test.dart:147,161,177
  every open-phase scenario passes kitSaved: true, or refusing: true
mobile/test/auth/no_secret_is_rendered_test.dart:286-291
  the helper's default is kitSaved: false, and no scenario uses it
  together with an open phase and a settings read that succeeds
mobile/lib/auth/offer_recovery_kit.dart:69
  if (settings.account.recoveryKitSaved) return;
mobile/lib/auth/offer_recovery_kit.dart:102-127,131-150
  _AskFirst and _CouldNotBeMade - the two dialogs
```

Both dialogs are safe today by inspection: their text is const and
nothing interpolates a failure into it. The walk exists to catch the
day somebody does, and it cannot, because these widgets are never built
while it runs.

# Goal

The walk covers the screens it is meant to cover.

# Acceptance Criteria

- A scenario opens the phase with the kit unsaved and a settings read
  that succeeds, so both dialogs are rendered inside the poisoned-text
  walk.
- The walk fails if a refusal's text is interpolated into either
  dialog.
- `cd mobile && fvm flutter test` is clean.

# Evidence

- `F112`'s re-review — the offer's two dialogs are not in the
  no-secret walk
- `mobile/test/auth/no_secret_is_rendered_test.dart:147`, `:161`,
  `:177`, `:286-291`
- `mobile/lib/auth/offer_recovery_kit.dart:69`, `:102-150`
