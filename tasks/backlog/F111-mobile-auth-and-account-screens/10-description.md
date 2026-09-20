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
                   asynchronous and string-valued, with two entry names
  the first call after enrolment is bootstrap(), which finds the labels
  and devices records through the settings before the first pull (F101)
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
- Whether a keychain that refuses is a blocking error or a degraded
  enrolment. `F103` made the core survive it; the screen has to say
  something.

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
- Widget tests cover each screen against the hand-written fake, with no
  core library present, including the refusals `F103`'s ladder can
  answer with.
- A non-local `http://` address raises a warning before anything is sent,
  and the warning says what is exposed and what is not.
- No Dart file in `mobile/` holds a key, speaks HTTP, or knows the
  enrolment ladder's order.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` describes the auth slice; nothing under `frontend/` is
  edited.

# Evidence

- `F103`'s `50-result.md` and `core/doc/architecture/account.md` — the
  ladder, the write order, what each refusal leaves behind, and the
  follow-up "no shell fills `SecureStore` yet"
- `ADR-0008`, `ADR-0019`, `ADR-0020`, `ADR-0005`, `ADR-0004`;
  `ADR-0042`'s "What a person can connect to"
- `doc/recovery.md`, `doc/encryption.md`
- `frontend/lib/auth/presentation/` and
  `frontend/doc/architecture/auth.md`, `keys.md` — the reference
