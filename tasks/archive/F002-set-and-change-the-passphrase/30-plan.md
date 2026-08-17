# Analysis

Position 24 of 34 in the v1 execution order.

The last v1 foundation and the largest single feature in it; everything it
touches - keyring, key material, recovery - is quiet by this point.

What the code already has, checked before starting:

- `KeyringVault.withPassphrase` / `withoutPassphrase` build the rewrapped
  material, and `unlock` already tries the passphrase wrap and then the
  recovery wrap in turn.
- `AccountApiClient.keyMaterial()` / `storeKeyMaterial()` are the read and
  the write; `AuthModule` owns the session-scoped client that carries the
  reaction to a refused token.
- `AuthService` holds the unlocked `Keyring`, but deliberately builds account
  clients *without* the revocation hook (it needs one only during enrolment),
  so the passphrase flow must not go through it.
- Nothing between the vault and the screen: no caller exists.

# Implementation Strategy

A domain service between the vault and the screen, built by `AuthModule`
because that is what owns the session's authenticated client
(`doc/adr/0022-features-are-modules.md`). The screen stays presentation.

**The safety property comes from the order, not from a rollback.** Read the
material, open it with the secret the user offered, rewrap *what came out*,
upload. Rewrapping the keyring the server's own material opened to is what
makes the new wrap agree with the recovery wrap by construction, so no
sequence of wrong answers can leave behind a wrap nobody can open. There is
no local state to undo either: the keyring on the device never changes, so a
failed upload leaves the account exactly as it was.

**The "current" field takes the passphrase or the recovery code**, because
`KeyringVault.unlock` already tries both and because `doc/recovery.md`'s
answer to "I forgot my passphrase" is to use the recovery code and set a new
one from an unlocked device. Setting the *first* passphrase asks for
nothing: there is no secret to prove, and the material is verified against
the device keyring's own recovery code instead.

# Files to Modify

- `frontend/lib/auth/domain/passphrase_service.dart` — new; the flow.
- `frontend/lib/auth/auth_module.dart` — builds and provides it; gains a
  `KeyringVault`.
- `frontend/lib/app.dart` — passes the vault in.
- `frontend/lib/auth/presentation/passphrase_screen.dart` — new; the form
  and what it says the passphrase does and does not protect.
- `frontend/lib/auth/presentation/account_screen.dart` — the way in.
- `frontend/test/auth/passphrase_service_test.dart` — new.
- `frontend/test/auth/passphrase_screen_test.dart` — new.
- `frontend/test/auth/account_screen_test.dart` — the tile.
- `frontend/test/support/test_harness.dart`, `test_auth.dart` — a signed-in
  harness, since the tile only exists for a device with a session.
- `doc/adr/0020-key-management.md` — the correction.
- `doc/recovery.md` — drop the "no screen yet" exception.
- `frontend/doc/architecture.md` — enrolment is no longer the only place a
  human secret is used.

# Task Checklist

- [x] Build the passphrase flow behind a button on
      frontend/lib/auth/presentation/account_screen.dart: set a passphrase,
      change it, remove it - each re-wrapping the keyring through
      KeyringVault.withPassphrase/withoutPassphrase and uploading with PUT
      /account/key-material.
- [x] Handle the failure the user will actually hit: a wrong current
      passphrase must never leave the account with a wrap nobody can open,
      so verify before writing and treat the upload as the commit point.
- [x] Say in the UI what the passphrase does and does not protect,
      consistent with doc/recovery.md.
- [x] Correct ADR-0020, which lists passphrase change as built.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **Argon2id is slow by design** (~600 ms, and more on a phone). Every
  verification and every rewrap pays it, so the form has to stay busy rather
  than look stuck.
- **A second wrap is a second target.** Adding a passphrase gives anyone
  holding a server dump a weaker thing to attack than the recovery code
  (`doc/adr/0020-key-management.md`), and the UI has to say so rather than
  imply the passphrase is added protection.
