# Sign the app out at once when the server says this device is signed out

# Abstract

When the first sync at opening learns that the server has signed this
device out, the app keeps reporting the account as open, holding a token
the server has already revoked, until some later action notices. And
when a sign-out cannot remove the stored secrets, the app is told the
account is gone, while the core's own state still says otherwise and
announces no change. Every path that ends signed out should end where
every other sign-out does, or the core's API page should say which does
not and what the app should do.

# Context

`T026` settled that a server saying this device is signed out drops the
session to `NoAccount`. Two paths reach that answer without going
through the drop.

```yaml
session.rs:340  (Reply::Opened { bootstrap }, events)
  bootstrap: PassOutcome::SignedOut is carried out as data; Opened is
  not a delegated reply, so nothing maps it onto the drop. The phase
  stays Open, holding a token the server has already revoked, until
  the next command or the next pass lands it.

the server-side sign-out handler
  if secrets.remove or closed() fails, the reply is still SignedOut —
  and no PhaseChanged follows it, so a shell is told the account is
  gone while the session says otherwise.
```

Both are small windows, and both end the same way in practice: the next
command or pass corrects it. What is missing is that nothing says so —
a shell reading `Phase::Open` right after an `Opened { SignedOut }` is
reading a phase that is about to be wrong, and nothing on
`application-api.md` warns it.

# Goal

Every path that ends signed out ends in the same place, with the same
one event behind it — or the page says which does not, and why.

# Acceptance Criteria

- An `Open` whose bootstrap answers `SignedOut` ends the session in
  `NoAccount` with exactly one `PhaseChanged`, or
  `application-api.md` states the delay and what a shell should do with
  it.
- A server-side sign-out whose `secrets.remove` or `closed()` fails
  still ends in `NoAccount` with one `PhaseChanged`, or the page says
  what it leaves instead.
- Tests pin both paths, including the failing-secret-store one.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `T026`'s `50-result.md` and `40-log.md` — the review that found both
- `core/crates/keepclone-core/src/application/session.rs:340` —
  `Reply::Opened { bootstrap }`
- `core/crates/keepclone-core/src/application/messages.rs:495` —
  `Opened`
- `core/doc/architecture/account.md` and
  `core/doc/architecture/application-api.md` — the phases and the
  commands


Noted by T031's preparation (2026-10-09): a signed-out account's remedy still reads `SyncNow`; it only shows before the session drops to `NoAccount`, which is this task's window, so this task takes it.
