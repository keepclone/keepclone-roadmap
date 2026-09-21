# Give the core an application API: the account's lifecycle

# Abstract

`F103` put everything between a server address and an open account in
the facade and nothing turned it into commands, so the lifecycle has no
message-shaped vocabulary, no state a shell routes on, and no binding
that can reach a server through `keepclone-core` alone.

# Context

Unit **2d** of `F100`, beside `F108` and `F109` and before `F110`.

This task was filed on 2026-09-21 for a narrow gap — `Enrolment::new`
needs an `Http` and the facade re-exports no implementation, so no
binding can call `server_info` or enrol through `keepclone-core` alone.
Preparing `F109` found the gap that one is a corner of, and `F100`'s map
carries it as unit 2d ("The account's lifecycle had no unit"):

```yaml
F103:  built enrolment, unlock, sign-out, the passphrase, the recovery
       kit, the API keys and the device list on the facade, generic over
       Http and SecureStore, proved against a live server
F107:  built the application API's vocabulary — Command, Reply, Failure,
       CoreEvent — and Application<H, C>, which owns an open Account
F110:  bridges "every command F107, F108 and F109 built"
F111:  draws screens for enrol, unlock, the passphrase, the recovery
       kit, the devices and sign-out
--->   no unit turns F103's methods into messages, and the original
       narrow gap is one symptom of that: the entry point a binding
       would construct does not exist either
```

## The lifecycle happens before an account is open

`Application` exists only once there is an open `Account`, and every one
of these acts happens before there is one. The message-shaped rule — one
entry point, plain data, ids rather than handles — means there cannot be
a second vocabulary for the time before: a shell would have two APIs and
a bridge two entry points. So the unit is a **session with explicit
states in front of `Application`**: no account on this device, enrolled,
open. One `dispatch`, a typed `Failure` for a command that does not fit
the state, and an event when the state changes. That is what a shell
routes its enrol, unlock and list screens on, and what `SignedOut` from
the server has to lead back to.

It is also the answer to the narrow gap. The ports — `Http`, `Clock`,
`SecureStore` — are given once, where that session is constructed, so a
native binding names `keepclone-core` and nothing behind it and a
browser one hands in its own adapter and its own clock.

## What this unit does not own

```yaml
devices:          F109's. Devices, RenameDevice and RevokeDevice are in
                  its vocabulary already, and its status carries
                  AccountState. Not restated here
settings:         F109's, MarkRecoveryKitSaved included
sign-out revoking this device on the server:
                  F105, in the backlog. Sign-out does what the facade's
                  sign_out does today — both secret-store entries gone
                  and every table emptied, and the server is not told
the screens:      F111's. This unit owns the commands, the replies, the
                  failures, the state and its event, and no wording
the bridge:       F110's. core/bindings/** is untouched
```

# Goal

A shell drives the whole path from a server address to an open account
through one `dispatch`, in plain data, knowing at every moment which of
three states the device is in — and a native binding constructs the
thing it dispatches to while naming `keepclone-core` and nothing behind
it.

# Acceptance Criteria

- Every lifecycle act `F103` built is a `Command` with a typed `Reply`:
  what the server says about itself, creating an account, enrolling,
  putting key material back, opening the account, the passphrase (read,
  set, change, remove), the recovery kit, the API keys (list, mint,
  revoke) and sign-out.
- **The session's state is a value a command answers and an event
  announces**, with three states — no account on this device, enrolled,
  open — and a command that does not fit the state is refused with a
  typed `Failure` rather than attempted.
- **A device the server has signed out lands where a device with no
  account lands.** `AccountState::SignedOut` on `F109`'s status and a
  refused call reach the same state, and the keyring and the records on
  the device survive it.
- **No secret reaches a string the API hands out, or a log.** A
  passphrase, a recovery code, an API key and a device token cross as a
  type whose `Debug` is a placeholder and whose bytes are wiped on drop;
  no `Failure` message and no `Debug` of a `Command` or a `Reply`
  contains one, pinned by a test that fails if one appears.
- **A caller with only `keepclone-core` in scope** constructs the
  session over the platform's HTTP and clock, reaches a real server and
  enrols, proved by a test that names no other crate. The generic path
  stays: a fake `Http`, a manual `Clock` and a fake `SecureStore` are
  still what the tests drive.
- **Additive only.** No existing `Command`, `Reply`, `Failure` or
  `CoreEvent` variant is renamed, reshaped or reordered; `messages.rs`
  stays free of `cfg`, `usize`, `u64`, `Range`, handles and callbacks;
  `F107`'s and `F108`'s test files are not edited.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings`, `cargo test` and the `wasm32-unknown-unknown` clippy line
  are clean, and `cairn arch check` reports no more than it does today.
- `core/doc/architecture/application-api.md` and
  `core/doc/architecture/account.md` describe the session's states, what
  each refuses, and what a binding owes a secret that crosses it.

# Evidence

- `F100`'s `10-description.md` — "The account's lifecycle had no unit"
  and the unit 2d row on the map
- `F103`'s `50-result.md` — what the facade has, and its follow-ups
  "the bindings do not expose any of this" and "a binding must not print
  these types"
- `F109`'s `30-plan.md`, under Risks: "the account lifecycle has no
  command surface and nobody owns it"
- `F110`'s criterion "every command and event `F107`, `F108` and `F109`
  built crosses the bridge", and `F111`'s list of screens
- `core/crates/keepclone-core/src/enrolment.rs` — `Enrolment::new`
  taking an `Http` with no defaulted entry beside it, where
  `Account::open` / `open_with` have both
- `core/crates/keepclone-core/src/lib.rs` — the `pub use` list, which
  carries `SecureStore` and no `Http`
- `core/crates/keepclone-core/src/application.rs` — `not_a_write`
  formatting a whole `Command` with `{:?}` into a `Failure::Internal`
  message: harmless while commands carry ids, a leak the moment one
  carries a passphrase
- `frontend/lib/auth/presentation/` and `frontend/lib/app.dart`'s gate,
  as the specification of what each state shows and what each refusal
  says
- `doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md` §5 —
  the default type parameters, and why `SystemClock` must never reach a
  browser build
