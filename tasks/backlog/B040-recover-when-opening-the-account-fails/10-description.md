# Let the app recover when opening the account fails once

# Abstract

When opening the account fails part-way (the keychain answers late after
the phone boots, or the first sync at opening fails), the core is left
holding no database. Every later action then fails with an internal
error while the app still shows the account as set up, until the app is
restarted. Nothing on disk is damaged, so a retry should simply work.

# Context

`T026` put a session in front of the ladder with three phases and one
dispatch. The transitions between them consume:

```yaml
enrolment.rs:501  Enrolment::open_account(self, …)   consumes
account.rs:296    Account::close(self) -> Storage    consumes
session.rs:327    mem::replace(&mut self.held, Held::Moving)
session.rs:414    the same, on the way back
session.rs:425    Held::Moving => Err(lost())
session.rs:480    "the session is holding no database"
```

`Held::Moving` is the hole between taking the value out and putting the
next one back. A transition that fails part-way — a transiently
unavailable keychain, a `SyncError` from the bootstrap — leaves it
there. The phase the session reports is still `Enrolled`, so a shell
retries `Open` and gets `Failure::Internal` for that command and every
other one after it.

Nothing on disk is wrong: the database file, the keyring entries and
the token are all intact, and a restart opens the account normally. It
is the live session that cannot be recovered, and `F111`'s screens are
where a person will meet it — a phone whose keychain answers slowly
after a boot is exactly the case.

# Goal

A failed `Open` leaves a session that still works: the storage is back
where a retry can reach it, and the phase the shell reads is the phase
the session is really in.

# Acceptance Criteria

- A transition that fails hands the `Storage` back to the session (or
  the session re-opens it), and the next command — including another
  `Open` — is answered on its own merits rather than with `Internal`.
- The phase reported after a failed transition is the true one, and a
  `PhaseChanged` is raised if it moved.
- A test drives a `SecureStore` that fails during `Open` and asserts
  both: the failure the command answers with, and that a retry then
  succeeds against the same session.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `T026`'s `50-result.md` and `40-log.md` — the review that found it
- `core/crates/keepclone-core/src/application/session.rs:70`, `:327`,
  `:414-425`, `:480` — `Held::Moving` and the failure it answers with
- `core/crates/keepclone-core/src/enrolment.rs:501` —
  `Enrolment::open_account`
- `core/crates/keepclone-core/src/account.rs:296` — `Account::close`
- `core/doc/architecture/account.md` — the three phases
- `F111` — the screens that will meet this on a real phone
