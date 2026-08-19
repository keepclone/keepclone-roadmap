# Put an account's keys back from a device that still holds them

# Abstract

Key material lost server-side, with the one device that could restore it
having no way to

# Context

An account can end up with its records intact and its `account_key_material`
row gone — an operator restores a backup that did not carry the row, or loses
it. `doc/security.md` already warns about it and tells operators to back the
row up with the log; what it does not say is that the app cannot repair the
state, even when the repair is sitting on a phone in the room.

A device enrolled before the loss still holds the keyring in its keychain. It
reads every note fine and goes on syncing. It cannot put the keyring back:

- `PassphraseService._storedMaterial` is the only writer outside enrolment,
  and it reads the material first — the 404 becomes an `ApiException`, not an
  offer to upload what this device holds.
- Adoption runs only inside `AuthService.enrol`, and this device is already
  enrolled.

Meanwhile the account decays. The next device to join sees a keyless account,
adopts it, and generates a **fresh** keyring: the old records are now
unreadable to it and its new records are unreadable to the phone. After
`B009` that first adoption is a create the server refuses to let anyone
replace, so the original keyring can never be restored — the split becomes
permanent at the moment somebody tries to fix it by joining.

The repair is possible because the recovery code lives *inside* the keyring:
a device holding one can rebuild the whole material document — the recovery
wrap — with no secret from the user. A passphrase wrap cannot be rebuilt, so
a re-seeded account comes back with the recovery wrap only.

# Goal

Give an account whose key material is gone a way back: the device that still
holds the keyring puts it back, and no device that holds nothing can adopt
the account out from under it.

# Acceptance Criteria

- `POST /account/key-material` is refused with 409 `account_has_records` on
  an account that has ever written to its log, so a device holding no keys
  cannot adopt a damaged account. An account that has never written still
  adopts exactly as `B009` defines - which is every legitimate adoption,
  including a retry after a failed first attempt.
- The server decides that from `accounts.last_seq`, a column this slice owns.
  It does not read, count or parse a record to do it.
- A signed-in device holding the account's keyring can put the keys back when
  the server has none. What it uploads is the recovery wrap of the keyring it
  holds, so afterwards every device that unlocks with that account's recovery
  code arrives at the same keys and the existing records open.
- A device with no keyring is never offered the repair, and a repair racing a
  device that already put keys back is refused by the server and reported as
  that, not as a generic failure.
- A repaired account carries the recovery wrap alone. The user is told the
  passphrase has to be set again, because it cannot be rebuilt from the
  keyring.
- The state is visible without going looking: a banner on the notes list, and
  the offer on the account screen. The passphrase screen stops telling the
  user to "sign in again with your recovery kit", which in this state wipes
  the device that held the only copy of the keys.
- A device enrolling into a keyless account that has records is told what is
  wrong - the account's keys are missing and a device that has them must put
  them back - and no session is left behind.
- Sync is unchanged: the device goes on pushing records sealed under the
  keyring it holds. They open for everyone once the keys are back, and no
  other keyring can be installed meanwhile.
- `doc/encryption.md`, `doc/security.md` and `doc/recovery.md` say how the
  account is repaired, and encryption.md stops offering adoption of an
  account that already holds records.

# Decided in preparation

```yaml
server_guard:  refuse adoption once an account has written. Every
               legitimate adoption happens on an empty log, so the rule
               costs nothing and closes the destructive path at its source
               instead of racing it.
retired:       adopting a pre-encryption account whose records are
               plaintext. `doc/encryption.md` offers it today; nothing has
               shipped, so such accounts exist only in a development
               database. The reader ladder still *reads* `enc: "none"`
               records - only adopting such an account goes.
surfaces:      a banner on the notes list and the offer on the account
               screen. Not a gate: the device works, and the repair is one
               action.
sync:          rides. The records are sealed under the keyring that is
               about to come back, and the server guard is what makes that
               safe.
```

# Evidence

- `doc/security.md` — the operator bullet on backing up `account_key_material`
  with the log, which names the state and stops there
- `frontend/lib/auth/domain/passphrase_service.dart` — `_storedMaterial`,
  the only writer outside enrolment, throwing on the 404
- `frontend/lib/auth/domain/auth_service.dart` — adoption lives inside
  `enrol` and nowhere else
- `frontend/lib/auth/presentation/passphrase_screen.dart` — `_messageFor`
  answers `no_key_material` with "Sign in again with your recovery kit",
  which wipes the device holding the only copy of the account's keys
- `backend/.../account/Account.kt` — `lastSeq`, "0 before its first write"
- `B009` — the create that makes a newcomer's adoption permanent
- Found while preparing `B009`, 2026-08-19
