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

## Open questions

- What `SecureStore` holds and when: the token, the wrapped keyring,
  the unlocked state between launches (ADR-0008, ADR-0020), and what a
  browser's WebCrypto-wrapped origin store needs from the same port.
- What sign-out wipes locally, and what a device the server signed out
  (F012) does — the same command or a second one.
- Whether listing and revoking devices belongs here or with the account
  screens; the server endpoints exist either way.

# Goal

A shell gets from nothing to an open, bootstrapped account, and back
out, through the core's commands alone, holding no key and speaking no
HTTP.

# Acceptance Criteria

- Through the facade alone a test enrols a new account, enrols a second
  device into it, unlocks with the passphrase and with the recovery
  code, opens the account and bootstraps; a wrong secret is
  `WrongSecret` and nothing more.
- The passphrase can be set, changed and removed, and the key material
  the server holds follows; the recovery code is generated and the kit
  flag set, as `doc/recovery.md` describes.
- Devices are listed, renamed and revoked; sign-out leaves nothing a
  later launch could unlock.
- `SecureStore` is a trait with a hand-written fake; no test touches a
  keychain.
- The live tests cover enrol-to-bootstrap against a backend of this
  branch; `cargo clippy` is clean on both targets.
- `core/doc/architecture/` gains the page for it and the slice registry
  matches.

# Evidence

- ADR-0038 (the ports); ADR-0020; ADR-0008; `doc/encryption.md`;
  `doc/recovery.md`
- `core/crates/keepclone-core/src/account.rs`, what `open` takes;
  `core/crates/keepclone-crypto/src/vault.rs`, `recovery_code.rs`
- `frontend/lib/auth/domain/`, the reference being replaced
- F098's and F101's results, Follow-up
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
