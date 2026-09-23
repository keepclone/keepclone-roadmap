# Say why the account left this device

# Abstract

`PhaseChanged` carries only the phase, so a shell dropped to
`NoAccount` cannot tell a sign-out it asked for from a server that
revoked or expired this device, and has nothing to say to the person.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs
  CoreEvent::PhaseChanged { phase: Phase }
  Phase { NoAccount, Enrolled, Open } - no payload
T026: a server saying this device is signed out drops the session to
  NoAccount
```

Revoke a phone from another device's Devices screen: the phone lands
on the connect screen with no word of why (`F111`'s device check 6),
and there is nothing in logcat either. `B060` is that screen's half;
this is the wire's, because a shell that guessed "no sign-out was in
flight, so the server did it" would be deciding in Dart what the core
already knows (`ADR-0038`). Google Keep lands a revoked device on the
sign-in screen with "You've been signed out" and nothing more. The old
client (`frontend/`) said nothing in any of these cases: every 401
took one path (`api_client.dart:364` → `signOutAfterRevocation`) to
the bare login screen, nothing persisted.

What the core can and cannot tell apart, read at the line:

```yaml
signed out here (Command::SignOut):
  tellable at the moment, and the shell already knows it (its own
  command answered Done). After a restart it cannot be told from a
  fresh install: sign_out removes both secret entries and empties the
  tables (enrolment.rs:184-189). Nothing to say, in Keep either.
the server refused this device's token:
  tellable. Every call carrying the token reads 401 as SignedOut
  (keepclone-sync http.rs:155-157, account/keys.rs:250,
  enrolment.rs:475); the session drops (session.rs:391-400), removing
  the token alone. A device holding a keyring and a bound database and
  no token is in exactly that state after a restart too.
revoked vs inactive for 90 days (ADR-0003 r5) vs any unknown token:
  NOT tellable. Both revoke and the inactivity job delete the device
  row (backend DeviceService.kt:57, :70); an unknown token gets a 401
  with an empty body (SecurityConfig.kt:60). Guessing inactivity from
  last_pull_at is an inference Keep does not make either.
the account deleted:
  no such thing exists (no endpoint); it would be the same 401.
the keychain lost the token alone:
  on a restart, the same state as the server's drop; settle already
  treats the two the same on purpose (session.rs:221-226).
an Open whose bootstrap ended SignedOut (T035):
  no drop until the next pass; the drop then lands through the same
  path. T035 makes it immediate; F131 does not.
```

Changes a message, so the bindings regenerate: runs alone, after
`B068`, `F125` and `F128`. `B069` is the stale sync screen left over
the connect screen after the same drop — a separate change in
`main.dart`'s routes, not folded in.

# Goal

A shell learns, from the phase it routes on, that this device holds an
account's notes the server no longer accepts it for, and says so; a
device that signed itself out, or never joined, carries nothing.

# Acceptance Criteria

- A drop to `NoAccount` caused by the server carries a typed cause, on
  `PhaseChanged` and on `Reply::Phase` alike; a drop caused by this
  device's own `SignOut`, and a fresh install, carry none.
- The cause survives an app restart for as long as the state it names
  holds — until the device joins an account again or signs out — and
  `core/doc/architecture/application-api.md` says so.
- Tests pin each case: the pass drop, the transfer-pass drop, the drop
  after an `Opened { bootstrap: SignedOut }`, the restart, the own
  sign-out, the fresh install, and the serde form the web client reads.
- The Flutter bindings are regenerated; the golden-path fixture carries
  no phase and does not change.
- The connect screen says in one sentence that this device was signed
  out, only when the cause says so; a widget test per case (`B060`).
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; `cd mobile && fvm flutter
  analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 6
- `core/crates/keepclone-core/src/application/messages.rs` —
  `PhaseChanged`, `Phase`
- `core/crates/keepclone-core/src/application/session.rs` — `settle`,
  `sign_out`, `the_server_signed_this_device_out`
- `backend/.../auth/DeviceService.kt`, `config/SecurityConfig.kt` —
  one bodiless 401 for every lost device
- `frontend/lib/core/network/api_client.dart:364`,
  `frontend/lib/auth/domain/auth_service.dart:383` — the old client's
  one silent path
- `T026`, `T035`, `B060`, `B069`
