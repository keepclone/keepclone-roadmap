# Result — T036

Branch `test/T036-test-a-refused-command-changes-nothing`, tip
`ae32cfc7` (base `630c580d`). Committed under the lead's permission.

## Commit

```text
test(core): show a command refused in the wrong state changes nothing

The phase gate's tests checked the error and at most the names in the
secret store, and a device the server signed out was not tested. Each
phase's refusals are now checked against every database row, every
secret-store value, the server's request log, the events and the phase.

An open account accepted CreateAccount, though no app sends it there
and the account it made could not be joined without signing out. It is
now refused with AccountAlreadyOpen; the API page, account.md and the
binding's doc comment say so.

Closes T036
```

## Summary

One helper, `refused_and_moves_nothing`, sends a phase's refused
commands and asserts, in this order: a `Snapshot` (every row of every
table, every secret-store entry with its value, the fake server's
request log) is unchanged; no event; the same phase; and every reply is
`Refused { failure }`. The four T026 refusal tests use it (two renamed),
and one new test covers the device the server signed out. The gate
gains one arm: `CreateAccount` in `Open` answers `AccountAlreadyOpen`
(V1).

Tests, by phase:

```yaml
NoAccount (fresh):
  every_account_command_on_a_device_with_no_account_says_so_and_moves_nothing
  (renamed from ..._says_so)
NoAccount (SignedOut, new):
  every_account_command_on_a_device_the_server_signed_out_says_so_and_moves_nothing
Enrolled:
  an_account_command_on_an_enrolled_device_is_refused_and_moves_nothing
  (now with CreateAccount)
Open, a note in an editor with an unsealed edit:
  opening_an_account_that_is_already_open_is_refused_and_moves_nothing
  (renamed from ..._is_refused)
  joining_or_creating_another_account_while_one_is_open_is_refused_and_moves_nothing
  (renamed from joining_another_account_while_one_is_open_is_refused;
  now with CreateAccount)
```

## Acceptance Criteria

1. **Each phase's refusals leave rows, entries and values, server and
   phase as they were, and raise no event.** The five tests above pass
   (`cargo test`, below). `account_commands()` gained `SetPassphrase`,
   `RemovePassphrase`, `RestoreKeys`, `MintApiKey`, `RevokeApiKey`; the
   no-account phases also send `Open`, `Enrolled` also `CreateAccount`,
   `Open` sends `Open`, `Enrol`, `RestoreKeysAndEnrol`,
   `CreateAccount`. They ran 20 times in a row, all green (the rows
   carry random ids).
2. **Each test fails when the gate stops refusing in its phase.**
   Scratch edits of `out_of_phase`, each reverted (the final source
   diff shows only the one arm):

   ```yaml
   NoAccount arm -> None:
     both no-account tests FAIL, on the answer:
     "CreateNote: Internal { the session is holding no database }"
     The state claim cannot fail here: nothing the bypass lets through
     reaches a database or the server (an account command finds no
     account; Open fails on the missing token first).
   Enrolled arm -> None:
     the enrolled test FAILS on the state: requests gained
     (Post, "/accounts")
   Open arms -> None:
     joining_or_creating... FAILS on the state: the note's sync record
     and the cursor row changed, device_token's value went
     device-token-1 -> device-token-2 (same name), and requests gained
     /auth/enrol, /account/key-material, /account/key-material:restore
     opening_... FAILS on the answer (Internal): open() answers before
     writing anything
   CreateAccount arm alone missing (the base gate, 630c580d):
     joining_or_creating... FAILS on the state: requests gained
     (Post, "/accounts"); the other 53 session tests passed
   ```
3. **`CreateAccount` while open is refused with `AccountAlreadyOpen`,
   and every page says so.** The test above passes on the branch and
   fails on the base (2). `out_of_phase` and its doc comment, the doc
   comment on `Failure::AccountAlreadyOpen`, the SC chart (`Open`'s
   refusal line, and `Enrolled` now lists `RestoreKeysAndEnrol`), the
   routing yaml and the sentence after it on `application-api.md` say
   it. `account.md`'s phase yaml leaves create out of `Open`, as before.
   The regenerated `messages.dart` carries the new doc comment; a second
   `flutter_rust_bridge_codegen generate` gave identical md5 sums over
   `frb_generated.rs` and `lib/src/rust/` (9 files).
4. **Checks clean.** `cargo fmt --check`: no output.
   `cargo clippy --all-targets -- -D warnings`: finished, no warning.
   `cargo test --no-fail-fast`: 1726 passed, 0 failed, 57 ignored, over
   98 test binaries. `fvm flutter analyze`: "No issues found!".
   `fvm flutter test`: "+2043: All tests passed!".

## Changes

```yaml
core/crates/keepclone-core/src/application/session.rs:
  out_of_phase refuses CreateAccount while Open; doc comment says why
core/crates/keepclone-core/src/application/messages.rs:
  doc comment on Failure::AccountAlreadyOpen names CreateAccount; no
  shape change
core/crates/keepclone-core/tests/session.rs:
  Snapshot, rows_of, rows_in, refused_and_moves_nothing,
  no_account_commands, open_and_writing; account_commands() widened;
  the four refusal tests rewritten on the helper; one new test
core/doc/architecture/application-api.md:
  SC chart takes/refusal lines; routing yaml; the server and events
  named in the "refused rather than attempted" sentence; one paragraph
  on why CreateAccount is refused while open
core/doc/architecture/account.md:
  Enrolled lists the repair-and-enrol (folded in)
mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart:
  regenerated; the doc comment only
```

## Tests

As in criterion 4. No check run by hand against a stack; no device run
(no shell behaviour changes: the phone sends `CreateAccount` only with
no account).

## Documentation

Updated: the API page, `account.md`, two doc comments. Left alone: the
SC chart's transitions and drop edge (T035's lines), and every test
outside the refusal tests and their helpers.

## Lead's steps

The brief took over `roady task start` and `roady task review`, the
store commit, and the reading list; it gave permission to commit in the
repository, which is done (`ae32cfc7`). The branch was cut from
`630c580d`, as the brief said, not from `main`.

## Follow-up

None.

## Noticed

- `tests/session.rs:580` says the signed-out device holds "the work it
  had not synced"; the setup writes no note first, so it holds the
  keyring and the account's rows only (reviewer's nit, not changed).
- `account.md:367`: the `Open` line omits sign-out, which an open
  account takes; the line predates the task.
