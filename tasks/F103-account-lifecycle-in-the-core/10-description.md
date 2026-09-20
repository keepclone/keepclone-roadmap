# Give the core the account's lifecycle: enrol, unlock, passphrase, recovery, devices

# Abstract

Everything between a server address and an open account, once, in the
core: enrol, the keyring's creation, unlock into an account, sign-out,
the passphrase, the recovery code, the device list, and the
`SecureStore` port a shell fills.

# Context

Unit 3 of F100's map, and shared with F099 in full. The facade's
`Account` is opened from a storage handle, a keyring as JSON and a
token, and all three are the caller's problem: the live tests enrol over
HTTP outside the core, `keepclone_crypto::vault::create`,
`with_passphrase`, `without_passphrase` and `recovery_code` exist and
are not reachable through the facade, the settings record's
recovery-kit flag is not re-exported, `device_names()` is the names map
and not the account's devices, and of ADR-0038's five ports
`SecureStore` does not exist. A shell today would have to speak HTTP and
hold key material to get to a first screen, which is two rules in a
shell.

It does not wait for the spikes. What crosses here is a handful of
commands with small plain answers — a secret in, a state out — so the
questions U008 settles about windows, events and keystrokes barely touch
it, and the rules are already specified: `doc/encryption.md`,
`doc/recovery.md`, ADR-0020, and the Dart `auth/domain` as the reference
implementation being replaced.

Rust only: the facade and the crates behind it, proven by `cargo test`
against the fake server and by live tests against a backend. No binding
work beyond keeping both bindings compiling; unit 4 bridges it.

## Settled in preparation, 2026-09-20

The maintainer was away; each of these is a default taken to keep the
plan whole, and each is listed in `30-plan.md` as open to veto.

- **`SecureStore` holds two entries and nothing else** — the device
  token and the unwrapped keyring, under separate names, because
  ADR-0008 and ADR-0020 lock them independently. Everything that
  identifies without authorizing — the device id, the server address,
  which account this database is bound to — is a `meta` row in the
  core's SQLite. Nothing is cached between launches anywhere else.
- **The port is asynchronous and string-keyed**, returning `impl
  Future` as `Http` and `Clock` do, so a Flutter keychain and a
  WebCrypto-wrapped origin store each fill it without a second shape.
- **Sign-out and a revocation are two different things.** Sign-out
  wipes both entries and every account row in the database, keeping
  only the device-scoped `meta` rows, so a later launch has nothing to
  unlock. A device the server signed out keeps everything: the engine
  already records `signed_out` on a 401, and re-enrolling into the same
  account keeps the database and re-reads the log from zero.
- **Devices and API keys belong here.** Listing, revoking and renaming a
  device, and minting the API key a recovery kit needs, are the core's
  commands; the screens are unit 5.
- **The 404 branch of enrolment is in scope** — adopting a keyless
  account, losing that race, and the repair of an account whose keys a
  server lost — because `doc/encryption.md` specifies it and a shell
  over a core without it is a regression against what is being replaced.

# Goal

A shell gets from nothing to an open, bootstrapped account, and back
out, through the core's commands alone, holding no key and speaking no
HTTP.

# Acceptance Criteria

- Through the facade alone a test enrols a new account, enrols a second
  device into it, unlocks with the passphrase and with the recovery
  code, opens the account and bootstraps; a wrong secret is
  `WrongSecret` and nothing more.
- Enrolment against an account with no key material adopts it; a device
  that loses that race opens what the winner stored; an account that has
  records is refused and leaves no session behind; an account whose keys
  the server lost is repaired from a device that holds the keyring.
- The passphrase can be set, changed and removed, and the key material
  the server holds follows; the recovery code is generated and the kit
  flag set, as `doc/recovery.md` describes.
- Devices are listed, renamed and revoked; API keys are listed, minted
  and revoked; sign-out leaves nothing a later launch could unlock, and
  a device re-enrolled into the same account keeps its unsynced edits.
- `SecureStore` is a trait with a hand-written fake; no test touches a
  keychain.
- Nothing on this path names `reqwest`: the facade compiles for
  `wasm32-unknown-unknown`, which is what proves the calls go through
  the `Http` port.
- The live tests cover enrol-to-bootstrap against a backend of this
  branch; `cargo clippy` is clean on both targets.
- `core/doc/architecture/` gains the page for it and the slice registry
  matches.

# Evidence

- ADR-0038 (the ports); ADR-0020; ADR-0008; ADR-0019; ADR-0029;
  `doc/encryption.md`; `doc/recovery.md`; `doc/security.md`
- `core/crates/keepclone-core/src/account.rs`, what `open` takes;
  `core/crates/keepclone-crypto/src/vault.rs`, `recovery_code.rs`
- `backend/doc/architecture/api.md`, the endpoint contract
- `frontend/lib/auth/domain/`, `frontend/lib/auth/data/`, the reference
  being replaced
- F098's and F101's results, Follow-up
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
