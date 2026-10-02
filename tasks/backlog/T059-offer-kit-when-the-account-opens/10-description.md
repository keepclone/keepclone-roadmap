# Offer the recovery kit once when the account opens, not on every redraw

# Abstract

The app tries to offer the recovery kit every time the main screen
redraws once the account is open, and only two global flags stop it
being offered twice. A double offer has already happened and was fixed
by adding the second flag, so any later change that causes redraws can
bring it back. The global flags also carry one test's state into the
next.

# Context

```yaml
mobile/lib/main.dart:142
  Phase.open => _open(), inside build()
mobile/lib/main.dart:146-149
  _open() calls _offerTheKit() unconditionally
mobile/lib/main.dart:121-127
  which schedules the offer in a post-frame callback
mobile/lib/auth/offer_recovery_kit.dart:42-54,156,160
  offerRecoveryKitOnce, guarded by _offeredThisProcess and
  _offerInFlight - two mutable module-level flags
```

`F112` already met one race here and fixed it with the second flag,
with a test that two draws while the settings read is in flight ask
once. The flags work. What remains is that the side effect is wired to
a rebuild rather than to the event it is about — entering the open
phase — so its correctness rests on state outside the widget, and any
future change that causes a rebuild puts it back in play.

Module-level mutable flags are also what make the offer untestable in
isolation: a second test in the same process sees the first one's
state.

# Goal

The offer is made once because it is made on the transition, not
because two booleans stopped it.

# Acceptance Criteria

- The offer fires from entering `Phase.open` — a phase listener or a
  state transition — and not from `build()`.
- The module-level flags go, or become state the widget owns and a test
  can reset.
- The existing test that two draws ask once still passes, and a new one
  drives several rebuilds without a phase change and asserts silence.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review and re-review — `_offerTheKit()` is a side effect in
  `build()`, and `_open()` is what makes the double-offer race
  reachable
- `mobile/lib/main.dart:121-127`, `:142`, `:146-149`
- `mobile/lib/auth/offer_recovery_kit.dart:42-54`, `:156`, `:160`
