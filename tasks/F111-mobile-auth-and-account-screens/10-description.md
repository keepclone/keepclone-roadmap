# Re-plumb enrolment, unlock and the account screens in mobile/

# Abstract

`F103` put the whole path from a server address to an open account in the
core and `F110` bridged it, and no screen drives it: `mobile/` has no way
in but a probe with the server address compiled into it.

# Context

Unit 5 of `F100`, and the first screens in `mobile/`. It works against
`F110`'s Dart interface and its fakes; it does not touch `api.rs` and it
does not edit `frontend/`, which it reads as the reference for what each
screen does.

The rules are all in the core already. `F103` built `Enrolment`, the
ladder, the write order, `restore_keys`, `sign_out`, the passphrase, the
recovery kit and the device list, generic over an `Http` port and a
`SecureStore` port, and proved the path against a live server. `F110`
then filled `SecureStore` with `flutter_secure_storage`
(`mobile/lib/core/secure_store_adapter.dart`) and gave every account
command a typed method on `CoreClient`. What is missing is the screens.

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
```

`frontend/lib/account_bootstrap.dart` is **not** ported: the bootstrap
is the core's, inside `Command::Open`. `frontend/lib/storage_unavailable.dart`
is not either — it is a browser's refusal to keep data, and this shell's
counterpart is the `CoreUnavailable` `main.dart` already draws.

Ported means the screen's knowledge of the flow and of Keep's phrasing,
re-based on the core's commands. Every rule — the ladder's order, what a
refusal leaves behind, whether a rejoin keeps the database — stays in the
core and is not re-implemented.

```yaml
what the screens meet, already settled:
  the keychain is filled and wired (F110); this unit adds no
  dependency, touches no file under mobile/lib/core/ and adds no
  message to api.rs
  opening and bootstrapping are one command — Command::Open
  { app_version }, answered by Reply::Opened { bootstrap }. The
  bootstrap finds the labels and devices records through the settings
  before the first pull (F101), and the PassOutcome it carries says how
  that first pass went; offline is one of its outcomes and not a failure
  a typed secret becomes a SecretString at one named crossing
  (mobile/lib/core/core_secrets.dart); the recovery kit is shown by the
  other, and only inside the dialog that shows it
```

## The `http://` warning

`ADR-0042` settles that the core keeps its own TLS and that a person
reaches a private server by installing their CA, with no in-app "trust
this anyway" and none planned. Its plain words say the cleartext question
is separate, and `F106` measures it. This unit puts the warning in front
of a person who types a non-local `http://` address on the enrolment
screen — the address is the one place they can see it before anything
is sent.

Both open questions — what the warning says and how hard it is to pass,
and whether "non-local" means loopback only — are answered with options
and a recommendation in `30-plan.md` (D1), for the maintainer to take or
strike. The core has no verdict for this and adding one would change
`api.rs`, which is serial; the plan puts the classification in one pure
function under `lib/auth/` and says why that is a named exception.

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

- The screens route on `Phase` and `PhaseChanged{phase}` and on nothing
  of their own; `main.dart` draws a real screen for `NoAccount` and for
  `Enrolled`, and the account screen is reachable once the account is
  open. No Dart re-derives whether a server is too old.
- Widget tests cover each screen against the hand-written fake, **with
  no core library present**, including every refusal the ladder can
  answer with, both `SecureStore` failures, a wrong secret, a server
  below the floor, and `Open` failing part-way (B040 is shown, not
  fixed).
- A typed secret crosses into the core exactly once, as a
  `SecretString`; the controller is empty afterwards; no `Command`,
  `Reply`, `Failure` or `StoreEntry` is rendered into a screen, a log
  line or an exception. The recovery kit's plaintext exists only while
  its dialog is on screen.
- A non-local `http://` address raises a warning before anything is sent,
  and the warning says what is exposed and what is not.
- Being offline is never shown as an error: `ServerInfo` unreachable,
  a bootstrap that could not reach the server, and an account screen
  that cannot list devices each say so and offer a retry.
- No Dart file in `mobile/` holds a key, speaks HTTP, or knows the
  enrolment ladder's order.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check 2>&1 | grep "mobile/"` empty.
- `mobile/doc/` describes the auth slice and carries the field
  properties a secret entry depends on; nothing under `frontend/`,
  `mobile/lib/core/`, `mobile/test/support/` or `mobile/pubspec.yaml` is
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
