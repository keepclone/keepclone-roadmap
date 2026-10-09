# Test that a command refused in the wrong state changes nothing

# Abstract

The core refuses a command that does not fit the device's state (no
account, set up but not open, open), and that refusal must leave
nothing behind. Today no test checks the database after such a refusal,
the one that checks the phone's secure storage compares only entry
names, and the open account's refusals and a signed-out device's are
checked for the error alone. Separately, creating an account is accepted
while an account is open, though no app sends it then and nothing can
join the account it makes without signing out first.

# Context

`T026` made the session refuse a command that does not fit the phase
(`Session::out_of_phase`, `session.rs:196`). `serve` runs it before
anything else, so a refusal by phase writes nothing today. The tests are
what would catch the gate moving.

```yaml
tests/session.rs, all added by T026:
  an_account_command_on_an_enrolled_device_is_refused_and_moves_nothing:
    the error, secret-store names (not values), the phase, the server's
    device count. Not the database. Not CreateAccount, not the lifecycle
    commands that write (SetPassphrase, RestoreKeys, MintApiKey, ...)
  every_account_command_on_a_device_with_no_account_says_so:
    the error only
  opening_an_account_that_is_already_open_is_refused:
    the error and the phase
  joining_another_account_while_one_is_open_is_refused:
    the error only
not tested at all:
  a device the server signed out (keyring and records kept, no token)
```

The property is about the phase gate only. A command that ran and then
refused may change state on purpose: T033's refused `Start`, `SignOut`
and `CloseNote` close every editor, the server's drop removes the token,
a failed enrolment may have bound the database. Those keep their own
tests.

`CreateAccount` while an account is open: the code and the routing yaml
on `application-api.md` accept it; the SC chart on the same page,
`account.md` and the doc comment on `Failure::AccountAlreadyOpen` leave
it out. `Enrolled` refuses it. The phone sends it only from the
no-account screen.

Decided (default under a lead, open to veto in `30-plan.md`): an open
account refuses `CreateAccount` with `AccountAlreadyOpen`, as it refuses
`Open`, `Enrol` and `RestoreKeysAndEnrol`. "Nothing moved" means every
database row, every secret-store entry and its value, no request to the
server, no event and the same phase.

# Goal

"A command the phase refuses changes nothing" is a tested property in
every phase, and the code and every page agree on which phase takes
`CreateAccount`.

# Acceptance Criteria

- In each phase — no account, signed out by the server, enrolled, open —
  every command that phase refuses answers its `Failure` and leaves the
  database rows, the secret-store entries and their values, the server
  and the phase as they were, and raises no event.
- Each of those tests fails when the phase gate stops refusing in its
  phase.
- `CreateAccount` while an account is open is refused with
  `AccountAlreadyOpen`; the SC chart and the routing yaml on
  `application-api.md`, `account.md` and the doc comment on
  `Failure::AccountAlreadyOpen` say so, and the generated Dart matches.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean, and `cd mobile && fvm flutter
  analyze` is clean after the binding is regenerated.

# Evidence

- `T026`'s review — where the gap was found
- `core/crates/keepclone-core/tests/session.rs:349`, `:445`, `:469`,
  `:488` — the four refusal tests
- `core/crates/keepclone-core/src/application/session.rs:118-132`,
  `:196-226` — `serve` and `out_of_phase`
- `core/doc/architecture/application-api.md:2734` (SC chart), `:2827`
  (routing yaml); `core/doc/architecture/account.md:355`
- `mobile/lib/auth/connect_screen.dart`, `mobile/lib/main.dart:286` —
  `CreateAccount` is sent only with no account
