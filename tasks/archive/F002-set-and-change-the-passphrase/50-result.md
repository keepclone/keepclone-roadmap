# Commit

```text
feat(auth): set and change the passphrase

An account could only ever be opened by the recovery code it was created
with: KeyringVault could rewrap and PUT /account/key-material accepted the
result, but nothing called either. Add the flow behind a tile on the account
screen -- set a passphrase, change it, remove it -- and say on that screen
what a passphrase does and does not protect, which is less than a user is
likely to assume.

PassphraseService reads the account's material, opens it with the secret
offered, seals the keyring that came out under the new passphrase, and
uploads. Sealing what the server's own material opened to is what makes the
new wrap agree with the recovery wrap beside it, so no wrong answer can
leave an account with a wrap nobody can open; the keyring on the device
never changes, so the upload is the only commit there is.
```

# Summary

`F002` closes the gap between a keyring that could be rewrapped and a
product that never rewrapped one. The mechanism was built and tested; the
caller did not exist, so an account kept its original recovery wrap for
life and `doc/recovery.md` carried an exception saying so.

The work is a domain service, a screen, and the honest paragraph that screen
needed. Nothing about the key hierarchy, the wire format or the server
changed — a passphrase has always been a second sealed copy of the same
keyring, and this is the first thing to produce one after account creation.

Three decisions are worth a reviewer's attention:

- **The current-secret field takes the passphrase *or* the recovery code.**
  `KeyringVault.unlock` already tries both, and `doc/recovery.md` answers "I
  forgot my passphrase" with "use your recovery code, then set a new one from
  an unlocked device" — which is unreachable if the field insists on the
  secret the user has forgotten. ADR-0020's recovery path 1 says the same
  thing in the abstract; this is what it means concretely, and the ADR now
  records it.
- **Setting the *first* passphrase asks for nothing, but still verifies.**
  There is no secret to prove, so the device's own recovery code opens the
  material instead. That is not ceremony: it is what catches material
  belonging to a different keyring, which a first passphrase would otherwise
  be sealed against while the recovery wrap beside it opened something else.
- **The service is built by `AuthModule`, not `AuthService`.** `AuthService`
  holds the vault and the keyring, but its account-client factory carries no
  revocation hook by design — it exists only for the calls between a token
  being issued and a session existing. A rewrap is an ordinary authenticated
  call long after that, so it goes behind the client that reports a refused
  token.

# Changes

**New**

- `frontend/lib/auth/domain/passphrase_service.dart` — `hasPassphrase`,
  `setPassphrase`, `removePassphrase`. Read, verify, rewrap, upload, in that
  order.
- `frontend/lib/auth/presentation/passphrase_screen.dart` — the form, the
  explainer, the loading and unreachable states, and a revealable secret
  field.

**Changed**

- `frontend/lib/auth/auth_module.dart` — takes a `KeyringVault`, builds
  `PassphraseService`, provides it.
- `frontend/lib/app.dart` — passes the vault in.
- `frontend/lib/auth/presentation/account_screen.dart` — the tile, beside
  "Devices and keys" and gated on a session the same way.

Two things about that tile are decisions rather than defaults. It **does not
say whether a passphrase is set**, because that is the account's state rather
than the device's and buying the answer costs a round trip for something a
user looks at about twice; the screen behind it reads and reports it. And it
**does not encourage setting one**, because ADR-0020 already settled that the
state worth surfacing is "no recovery kit has been saved" — a data-loss risk
— rather than "this account has no passphrase", which is a convenience, and
`RecoveryKitBanner` already carries the one that matters.

The wording says **recovery code**, never "kit", and that distinction is
load-bearing: the kit is a server address, an API key and a recovery code,
and a passphrase stands in for the last of those alone. `AuthService.enrol`
still needs the API key on every new device, so any phrasing that offers to
free a user from "the kit" promises what the feature does not deliver.
`doc/recovery.md` now says so outright.

# Tests

`fvm flutter test`: **618 passed, 9 skipped**. The skips are
`test/integration/`, which excuses itself with no backend running.

24 of those are new:

- `test/auth/passphrase_service_test.dart` (13) — the contract, against the
  real crypto and a real `AccountApiClient` over a `MockClient` that stores
  the document without looking inside, as the server does. It covers setting,
  changing, removing, changing with the recovery code in place of the
  passphrase, a wrong secret, an empty secret, material belonging to other
  keys, a refused upload, and an account with no material at all. The
  "leaves the account untouched" assertions read the fake server's stored
  document, so they assert on what an account would actually be left holding.
- `test/auth/passphrase_screen_test.dart` (11) — the states, the copy, what
  reaches the service, and the two client-side refusals that never reach it.
- `test/auth/account_screen_test.dart` (+2) — the tile is offered to a
  signed-in device and reaches the screen, and is absent from a signed-out
  one.

`test/support/` grew a signed-in `AuthService` and an optional one on
`TestHarness`, because the tile only exists for a device with a session and
the harness could only build a signed-out device.

`fvm flutter analyze` is clean and `fvm dart format` changes nothing.

# Documentation

- `doc/adr/0020-key-management.md` — a revision recording that "Passphrase
  change — Built" was true of the mechanism and not of the product until now,
  and what the screen had to settle that the ADR did not.
- `doc/recovery.md` — the status blockquote loses its exception, "I forgot my
  passphrase" loses its "no build offers one yet" parenthetical, and a new
  section says where the flow lives and, plainly, that a passphrase is a
  convenience rather than protection.
- `frontend/doc/architecture.md` — the Keys section no longer says enrolment
  is the only place a human secret is used, and describes the rewrap and why
  it is built where it is. "Things that bit us" gains the discovery below.

# Follow-up

- **Argon2id never completes inside `testWidgets`, at any `p`.** It yields
  through real timers and a widget test's clock is fake, so the await never
  resumes and the test hangs rather than failing. This is a different trap
  from the `p > 1` isolate one ADR-0020 records, and it is now written down.
  Anything that stretches a passphrase from a widget therefore cannot be
  widget-tested end to end; the service test is where that lives.
- **`F031` (biometric lock)** will make `AuthService.keyring` observable, and
  `PassphraseService` reads it through a getter for that reason — a locked
  device holding no keyring cannot rewrap, and will need to say so rather
  than throw the `StateError` that stands there now for a wiring fault.
- **Nothing surfaces that an account has a passphrase** anywhere but this
  screen. If a settings screen lands (`F025`), that is where a standing
  answer would belong, not on a tile that would pay a request per open.
