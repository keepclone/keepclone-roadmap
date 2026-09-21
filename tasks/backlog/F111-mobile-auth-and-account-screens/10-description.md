# Re-plumb enrolment, unlock and the account screens in mobile/

# Abstract

`F103` put the whole path from a server address to an open account in the
core, and no shell fills it: `mobile/` has no way in, and `SecureStore`
has no implementation outside a test fake.

# Context

Unit 5 of `F100`, and the first screens in `mobile/`. It works against
`F110`'s Dart interface and its fakes; it does not touch `api.rs` and it
does not edit `frontend/`, which it reads as the reference for what each
screen does.

The rules are all in the core already. `F103` built `Enrolment`, the
ladder, the write order, `restore_keys`, `sign_out`, the passphrase, the
recovery kit and the device list, generic over an `Http` port and a
`SecureStore` port, and proved the path against a live server. What is
missing is the platform's half: a keychain, and screens.

`T026` then turned all of it into commands and `F109` added the devices,
so the vocabulary these screens drive is settled rather than expected
(`core/doc/architecture/application-api.md`):

```yaml
phases:   NoAccount | Enrolled | Open, with PhaseChanged{phase} as the
          event. There is no "Locked": the passphrase is asked of a NEW
          device adopting the account's keys, never of this one
commands: ServerInfo, CreateAccount, Enrol, RestoreKeysAndEnrol, Open,
          SignOut, Passphrase, SetPassphrase, RemovePassphrase,
          RestoreKeys, RecoveryKit, ApiKeys, MintApiKey, RevokeApiKey
          (T026), and Devices, RenameDevice, RevokeDevice (F109)
refusals: a command that does not fit the phase is refused before any
          work; ServerDescription.too_old is derived in the core, so
          the screen reads a verdict rather than comparing versions
```

## What is ported, and from where

```yaml
frontend/lib/auth/presentation/:
  login_screen.dart          the server address, enrol, and what a
                             refusal says
  account_screen.dart        the account, its keys, sign-out
  passphrase_screen.dart     set and change (F002)
  recovery_kit_banner.dart   and recovery_kit_dialog.dart (doc/recovery.md)
  devices_screen.dart        the account's devices, renaming one
  keys_missing_banner.dart   what a device without key material says
frontend/lib/account_bootstrap.dart, storage_unavailable.dart:
  the states before an account is open
```

Ported means the screen's knowledge of the flow and of Keep's phrasing,
re-based on the core's commands. Every rule — the ladder's order, what a
refusal leaves behind, whether a rejoin keeps the database — stays in the
core and is not re-implemented.

```yaml
platform glue this unit fills:
  SecureStore  ->  flutter_secure_storage, as ADR-0008 requires. F103's
                   hand-written fake is the contract; the port is
                   asynchronous and string-valued, with two entry names.
                   F110 settles how it is handed over: two fallible Dart
                   callbacks given at start(), with the core keeping the
                   write order
  opening and bootstrapping are one command — Command::Open
  { app_version }, answered by Reply::Opened { bootstrap }. The
  bootstrap finds the labels and devices records through the settings
  before the first pull (F101), and the PassOutcome it carries says how
  that first pass went; offline is one of its outcomes and not a failure
```

## The `http://` warning

`ADR-0042` settles that the core keeps its own TLS and that a person
reaches a private server by installing their CA, with no in-app "trust
this anyway" and none planned. Its plain words say the cleartext question
is separate, and `F106` measures it. This unit puts the warning in front
of a person who types a non-local `http://` address on the enrolment
screen — the address is the one place they can see it before anything
is sent.

## Open questions

- What the warning says and how hard it is to pass. Keep has no
  counterpart to copy, and the wording is the maintainer's call; the
  honest default is a warning that explains what an eavesdropper would
  see (`ADR-0001`: the device token and the request metadata, never note
  content) and lets the person continue.
- Whether "non-local" means loopback and RFC1918, or loopback only.

## A keychain that refuses

Settled on the core's side, so the screen reads a verdict rather than
deciding one:

```yaml
unreachable at construction:  a Session::new error — there is no
                              session, and the app cannot go on
a refused write:              Failure::SecureStoreRefused, and
                              Failure::SecureStoreUnavailable where the
                              store is there and will not answer
```

What is left for this unit is what each of the two says to a person,
which is wording rather than a branch.

# Goal

A person installs the app, types their server's address, creates or joins
an account, unlocks it, sets a passphrase, keeps the recovery kit, sees
their devices and signs out — with no key and no HTTP call in Dart.

# Acceptance Criteria

- Enrol, unlock, passphrase, recovery kit, devices and sign-out all work
  on a device against a stack of the branch, and every one of them goes
  through `F110`'s interface.
- `SecureStore` is filled by `flutter_secure_storage`, and the keys and
  the token live there (`ADR-0008`); `ADR-0038`'s `built_note` records
  that the port now has a shell.
- The screens route on `Phase` and `PhaseChanged{phase}` and on nothing
  of their own; no Dart re-derives whether a server is too old.
- Widget tests cover each screen against the hand-written fake, with no
  core library present, including the refusals `F103`'s ladder can
  answer with and both `SecureStore` failures.
- A non-local `http://` address raises a warning before anything is sent,
  and the warning says what is exposed and what is not.
- No Dart file in `mobile/` holds a key, speaks HTTP, or knows the
  enrolment ladder's order — the `SecureStore` adapter passes the
  keyring document through as an opaque string it never parses.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` describes the auth slice; nothing under `frontend/` is
  edited.

# Evidence

- `F103`'s `50-result.md` and `core/doc/architecture/account.md` — the
  ladder, the write order, what each refusal leaves behind, and the
  follow-up "no shell fills `SecureStore` yet"
- `T026`'s `50-result.md` and
  `core/doc/architecture/application-api.md` — the three phases, the
  commands each one takes, and the failures they answer with
- `F109`'s `50-result.md` — `Devices`, `RenameDevice`, `RevokeDevice`
- `ADR-0008`, `ADR-0019`, `ADR-0020`, `ADR-0005`, `ADR-0004`;
  `ADR-0042`'s "What a person can connect to"
- `doc/recovery.md`, `doc/encryption.md`
- `frontend/lib/auth/presentation/` and
  `frontend/doc/architecture/auth.md`, `keys.md` — the reference
