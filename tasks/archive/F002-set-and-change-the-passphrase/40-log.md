# Execution Log

## 2026-08-13 — agent — context read, plan refined

Read the task files, `schema.yml`, `instructions.md`, then the code the task
names: `keyring_vault.dart`, `key_material.dart`, `auth_service.dart`,
`auth_api_client.dart`, `auth_module.dart`, `account_screen.dart`,
`devices_screen.dart`, `api_client.dart`, and the docs — ADR-0020,
`doc/encryption.md`, `doc/recovery.md`, `frontend/doc/architecture.md`.

Findings that moved the plan:

- `AuthService` owns the vault and the keyring, but its account-client
  factory deliberately carries **no** revocation hook — the comment says it
  exists only for the calls between a token being issued and a session
  existing. So the passphrase flow cannot ride on it; it has to use
  `AuthModule.accountApi`, which is the one client that reports a refused
  token. That decides where the new service is built.
- `KeyringVault.unlock` already tries the passphrase wrap and then the
  recovery wrap, so one "current secret" field can accept either. That is
  also what `doc/recovery.md` promises under "I forgot my passphrase".
- There is no local state to commit: a rewrap does not change the keyring,
  and key material lives only on the server. So "upload is the commit point"
  needs no transaction — it needs the verification to happen *before* the
  PUT, and the new wrap to seal the keyring the server's own material opened
  to rather than whatever this device happens to hold.

Recorded the refined strategy in `30-plan.md`. Next: write
`PassphraseService`, then the screen, then the tests.

## 2026-08-13 — agent — implementation

Built, in this order:

1. `auth/domain/passphrase_service.dart` — `hasPassphrase`, `setPassphrase`,
   `removePassphrase`. `AuthModule` gains a `KeyringVault` and provides the
   service; `app.dart` passes the vault in.
2. `auth/presentation/passphrase_screen.dart` — loads the material, shows
   the state, and carries the explainer. `account_screen.dart` gains the
   tile, beside "Devices and keys" and gated the same way on a session.
3. Tests: `passphrase_service_test.dart` (the contract, over a real
   `AccountApiClient` on a `MockClient`), `passphrase_screen_test.dart` (the
   states and the copy), and tile assertions in `account_screen_test.dart`.

Two decisions worth keeping:

- **A missing `no_key_material` is re-raised as an `ApiException`** rather
  than becoming a `StateError`. `AccountApiClient.keyMaterial()` turns that
  404 into `null` precisely so the caller decides what it means, and here it
  means "there is nothing to rewrap" — a server-state fault the screen can
  word, not a wiring bug.
- **The first passphrase is verified against the device keyring's recovery
  code.** There is no current secret to prove, but the material still has to
  be checked to belong to this keyring, or the new wrap would open different
  keys from the recovery wrap beside it.

The test harness had to learn about a signed-in device: the tile is gated on
a session, and `TestHarness` only ever built a signed-out `AuthService`.
Added `signedInAuthService()` to `test/support/test_auth.dart` and an
optional `authService` to `TestHarness`, which also now provides a
`PassphraseService` over a transport that refuses to open a socket — the
same stance the harness already takes for sync.

## 2026-08-13 — agent — Argon2id will not run in a widget test

The first `passphrase_screen_test.dart` drove the real service over a fake
transport and hung until the runner killed it. Probed it directly: a bare
`testWidgets` that awaits `KeyringVault.withPassphrase` never returns.
Argon2id yields through real timers and a widget test's clock is fake, so the
await is never resumed — and it hangs rather than failing, so there is
nothing to read.

This is *not* the `p > 1` isolate trap ADR-0020 records; it happens at the
settled `p = 1` as well. Recorded it in `frontend/doc/architecture.md` under
"things that bit us", beside the existing Argon2 entry.

Consequence for the tests: the widget test drives a hand-written
`PassphraseService` (a fake implementing it, which Dart allows across
libraries), and the real service is exercised against the real crypto in
`passphrase_service_test.dart`, an ordinary VM test. The screen's own taps
also needed `ensureVisible` first — the explainer makes the form taller than
the 800×600 test window, so a plain `tap` on the button below it landed on
nothing and the assertions failed one step later.

## 2026-08-13 — agent — validation

`fvm flutter analyze`: no issues, from `frontend/`.
`fvm dart format --set-exit-if-changed lib test`: clean.
`fvm flutter test`: **618 passed, 9 skipped** — the skips are
`test/integration/`, which excuses itself when no backend is running, as
designed.

Of those, 24 are new: 13 in `passphrase_service_test.dart`, 11 in
`passphrase_screen_test.dart`, plus 2 added to `account_screen_test.dart`.

Docs updated in the same pass: ADR-0020 gains a revision saying the "Built"
row was ahead of the code until now and recording what the screen had to
settle that the ADR did not (the current-secret field takes either secret);
`doc/recovery.md` drops its "no screen yet" exception and its parenthetical
and gains a section on where the flow lives; and
`frontend/doc/architecture.md`'s Keys section no longer claims enrolment is
the only place a human secret is used.

Status moved to `review`.

## 2026-08-13 — agent — review feedback: the tile said something untrue

The user read the tile subtitle, "Connect a new device from memory, not from
your kit", as unclear and asked whether "kit" should be "recovery kit".
Checking the vocabulary against `recovery_kit_dialog.dart` showed the phrase
was not merely unclear but **wrong**: the kit is three things — server
address, API key, recovery code — and a passphrase stands in for the
*recovery code alone*. `AuthService.enrol` still requires the API key on
every new device, so "not from your kit" promised something the feature does
not deliver.

Fixed in the three places carrying the same conflation:

- the tile subtitle, now "A second way to unlock a new device, besides your
  recovery code", which reuses the screen's own opening line so the two read
  as one thought;
- the screen's lead sentence, "connected from memory" → "unlock a new device
  with something you remember";
- `doc/recovery.md`, which gains a sentence saying outright that a passphrase
  replaces the code and not the kit.

"Unlock" rather than "connect" throughout, deliberately: connecting a device
is the API key's job and unlocking it is this one's, and keeping the two
verbs apart is what stops a reader thinking a passphrase replaces the kit.

Two decisions settled in the same exchange, both recorded here because they
are choices rather than findings:

- **The tile does not encourage setting a passphrase**, and will not.
  ADR-0020 already decided the state worth surfacing is "no recovery kit has
  been saved", not "this account has no passphrase" — the first is a
  data-loss risk and the second is a convenience, and `RecoveryKitBanner`
  already carries the one that matters. A second standing nudge would compete
  with it.
- **The tile does not show whether one is set.** It would take a round trip
  for an answer a user looks at about twice, which the user judged a poor
  trade. The screen behind it still reads and reports the state.
- **No help icon or modal on the tile.** The screen one tap away already
  carries the full explainer; a second door to the same room is not worth
  the chrome.

`fvm flutter analyze` clean, `fvm dart format` clean, `fvm flutter test`
618 passed / 9 skipped, unchanged.
