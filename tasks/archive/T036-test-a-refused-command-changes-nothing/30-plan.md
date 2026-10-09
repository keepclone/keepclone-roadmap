# Plan — T036

## Open to veto

Closed by the preparer under a lead, with the default that has the best
grounding. Each stands unless the maintainer says otherwise.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| V1 | `CreateAccount` while an account is open: refuse it, or let the chart list it? | Refuse it with `AccountAlreadyOpen`, as `Open`, `Enrol` and `RestoreKeysAndEnrol` are | The only shell sends it from the no-account screen (`connect_screen.dart`); `Enrolled` already refuses it; `account.md` and the SC chart already leave it out of `Open`; an account made while one is open cannot be joined without a sign-out, and an account cannot be removed from the app, so the only result is an orphan account. Only the yaml routing rule ("everything but …") and the code accept it |
| V2 | Which refusals does "changes nothing" cover? | Only refusals by the phase gate (`out_of_phase`): a command refused before it ran | A command that ran and then refused may change state on purpose: T033's refused `Start`, `SignOut` and `CloseNote` close every editor; the server's drop removes the token; a failed enrolment may have bound the database. Those are pinned by their own tests and stay out of this claim |
| V3 | What is "nothing moved"? | Every row of every table, every secret-store entry with its value, no request to the server, no event, the same phase | Disk and the secret store are what the API page promises. The server is added because a refused `CreateAccount` or `RecoveryKit` writes nothing local even when it runs, so without it those claims cannot fail. No event and the same phase are what the page says a command that moved nothing raises |
| V4 | Extend the T026 tests, or add a parallel set? | Extend the four T026 refusal tests in place, renaming where the name stops being true | A parallel set leaves two tests per claim, one of them weaker |
| V5 | Which commands does each phase's test send? | `account_commands()` plus the five lifecycle commands it lacks that write when they run (`SetPassphrase`, `RemovePassphrase`, `RestoreKeys`, `MintApiKey`, `RevokeApiKey`), plus the lifecycle commands that phase refuses (`Open` with no account; `CreateAccount` while enrolled; `Open`, `Enrol`, `RestoreKeysAndEnrol`, `CreateAccount` while open) | The helper is a sample of each group by design ("over what a command needs, not over a list"); the claim only has teeth for commands that would write if they ran |
| V6 | The signed-out no-account phase (keyring and records kept) | Covered as its own case | It is the one no-account device that holds something to lose: the unsynced work and the only key that reads it |

No question here needs an ADR. ADR-0038 fixes three phases and a command
vocabulary; which command each phase takes is the API page's, not a
record's.

## Analysis

The phase gate is `Session::out_of_phase`
(`core/crates/keepclone-core/src/application/session.rs:196-226`). `serve`
(`:118-132`) calls it first and returns `Reply::Refused` with no events
before anything else runs. So a refusal by phase writes nothing today.

What each phase refuses today, and what pins it:

```yaml
NoAccount { cause: None }:          # a fresh device
  refused:  every command but Start, Phase, ServerInfo, SignOut,
            CreateAccount, Enrol, RestoreKeysAndEnrol  -> NoAccount
  test:     every_account_command_on_a_device_with_no_account_says_so
            (T026) — the Failure only
NoAccount { cause: SignedOut }:     # keyring + records kept, no token
  refused:  the same
  test:     none
Enrolled:
  refused:  every command but Start, Phase, ServerInfo, SignOut, Open,
            Enrol, RestoreKeysAndEnrol  -> AccountNotOpen
            (CreateAccount among them)
  test:     an_account_command_on_an_enrolled_device_is_refused_and_moves_nothing
            (T026) — the Failure, the secret-store *names*, the phase,
            and the server's device count. Not the database, not the
            secret values, not CreateAccount, not the lifecycle
            commands that write
Open:
  refused:  Open, Enrol, RestoreKeysAndEnrol  -> AccountAlreadyOpen
  accepted: CreateAccount (falls into `_ => None`, then dispatch_now
            answers it before the application sees it)
  tests:    opening_an_account_that_is_already_open_is_refused (T026)
            — Failure and phase; joining_another_account_while_one_is_open_is_refused
            (T026) — Failure only
```

How a moved gate would show, which is what the tests must be able to
catch:

- In `NoAccount` and `Enrolled` an account command would reach
  `delegate`, which finds `Held::Closed` and answers `Failure::Internal`.
  The lifecycle commands handled in `dispatch_now` would run for real:
  `Open` would open, `CreateAccount` would reach the server.
- In `Open`, `Enrol` would call `closed()` (`join`, `:316`; `closing`,
  `:544`), which seals every editor, cancels both passes and closes the
  account before joining. `Open` would `mem::replace` the held account
  with `Held::Moving` and never put it back (`open`, `:369-374`): every
  later command answers `Internal`.

The tests sit in `core/crates/keepclone-core/tests/session.rs`:
`account_commands()` at `:376`, the refusal tests at `:349`, `:445`,
`:469`, `:488`, and `dropped_by_the_server` at `:711` reaches the
signed-out phase. `FakeSecureStore` (`tests/support/mod.rs:59`) offers
`names()` and `peek(name)`, which together read every entry with its
value. `FakeServer`
(`keepclone-sync/tests/support/fake_server.rs`) offers `requests()`. The
file already opens a second `rusqlite::Connection` on the device's
database while a session holds it (`:1044`).

The docs disagree on `CreateAccount` while open:

```yaml
code (out_of_phase):                       accepts
application-api.md yaml routing (:2827):   accepts ("everything but Open,
                                           Enrol and RestoreKeysAndEnrol")
application-api.md SC chart (:2734):       leaves it out of Open's "takes"
account.md (:355-360):                     leaves it out of Enrolled and Open
messages.rs Failure::AccountAlreadyOpen:   names Open, Enrol,
                                           RestoreKeysAndEnrol
```

The SC chart is also short elsewhere: `Enrolled`'s "takes" and `Open`'s
refusal line leave out `RestoreKeysAndEnrol`, which the code and the
yaml include.

## Implementation Strategy

1. **Make the gate refuse `CreateAccount` while open (V1).** One arm in
   `out_of_phase`'s `Phase::Open` match, answering `AccountAlreadyOpen`.
   Its doc comment, `Failure::AccountAlreadyOpen`'s doc comment, the yaml
   routing rule, the SC chart and `account.md` say the same. The doc
   comment on `Failure` crosses into the generated Dart, so the Flutter
   binding is regenerated; no shape changes.
2. **Make each phase's refusal test assert the whole claim (V3, V4).**
   For each of the four phases, the refusals leave the database rows,
   the secret-store entries and values, the server's request log, the
   events and the phase as they were — and each refused command answers
   that phase's `Failure`.
3. **Give each test something to lose (V6).** A claim that nothing moved
   on an empty device cannot fail. The device in each case must hold
   what a run command would change: in `Enrolled`, the bound database and
   both entries; in signed-out `NoAccount`, the records and the keyring;
   in `Open`, stored notes and a note open in an editor with an edit not
   yet sealed. The fresh `NoAccount` case holds only a migrated empty
   database; it stays, for the Failure and the no-request claim.
4. **Widen the command sample (V5).** `account_commands()` gains the
   five writing lifecycle commands; each phase's test also sends the
   lifecycle commands that phase refuses.
5. **Show each claim can fail.** With the phase gate bypassed for one
   phase in a scratch edit that is reverted, that phase's test fails.

Rejected on the way:

- **Comparing the database file's bytes.** The storage runs in WAL mode
  (`keepclone-storage/src/lib.rs:224`): a write lands in the `-wal` file
  and the main file stays the same until a checkpoint, so a byte
  comparison of the main file passes over a real write.
- **Comparing secret-store names only**, as the T026 test does. A
  rewritten token keeps its name.
- **Letting the chart list `CreateAccount` (V1's other branch).** It
  keeps an asymmetry nothing explains (refused while enrolled, accepted
  while open) for a command no shell sends while open.
- **Taking `CreateAccount` in every phase, beside `ServerInfo`.** It
  writes nothing local, but it makes orphan accounts easier to make, and
  nothing needs it.
- **Asserting in-memory state** (open editors, passes in flight, views).
  A moved gate that changed them in `Open` also writes the database and
  the secret store, which the claim already covers.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/session.rs:
  out_of_phase: CreateAccount in Phase::Open -> AccountAlreadyOpen; its
  doc comment says which lifecycle commands an open account refuses
core/crates/keepclone-core/src/application/messages.rs:
  the doc comment on Failure::AccountAlreadyOpen names CreateAccount.
  No variant, field or derive changes
core/crates/keepclone-core/tests/session.rs:
  account_commands() gains SetPassphrase, RemovePassphrase, RestoreKeys,
  MintApiKey, RevokeApiKey; the four T026 refusal tests assert the whole
  claim; one new test for the signed-out no-account phase; a refused
  CreateAccount while open is pinned; helpers stay local to this file
core/doc/architecture/application-api.md:
  SC chart (:2734-2779): Open's refusal line lists Open, Enrol,
  RestoreKeysAndEnrol and CreateAccount; Enrolled's "takes" lists
  RestoreKeysAndEnrol. Routing yaml (:2827-2840): Open's line names
  CreateAccount among the refused. The sentence after it (:2841-2843)
  names the server beside disk and the secret store
core/doc/architecture/account.md:
  :355-360 only if it reads as allowing CreateAccount while open; today
  it does not
core/bindings/flutter/src/frb_generated.rs and
mobile/packages/keepclone_core/lib/src/rust/:
  regenerated for the doc comment, never edited by hand
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a line
   in `40-log.md`.
2. Write the tests for the four phases with the gate unchanged. All pass
   except a refused `CreateAccount` while open.
3. Change the gate for `CreateAccount` while open; the whole file
   passes.
4. Show each phase's test fails with the gate bypassed for that phase in
   a scratch edit that is reverted. Say in the result which claim
   failed.
5. Update the doc comments, the API page and, if needed, `account.md`.
6. Regenerate the Flutter binding; show regenerating again changes
   nothing (the `md5sum` gate in `doc/toolbox.md`).
7. Run the product checks.

## Boundaries

- **Do not touch how a command that ran answers a refusal.** `closing()`,
  `close_every_editor`, `start`, `sign_out`, `the_server_signed_this_device_out`
  and the enrolment ladder stay as they are. T033 made a refused `Start`,
  `SignOut` and `CloseNote` close every editor on purpose; T035 changes
  the drop. Their tests (`a_start_refused_by_one_seal_still_closes_every_note`,
  `a_sign_out_refused_by_one_seal_still_closes_every_note`,
  `a_refused_close_has_closed_the_note_and_restates_the_status`,
  `a_refused_sign_out_leaves_the_transfer_in_flight`,
  `each_way_onto_an_account_can_fail_has_a_refusal_of_its_own`) do not
  change.
- **`out_of_phase` changes by one arm**: `CreateAccount` while open.
  Nothing else it accepts or refuses moves, and it stays ahead of every
  other step in `serve`.
- **No shape in `messages.rs` changes**: no variant, field or derive.
  Only the doc comment on `Failure::AccountAlreadyOpen`.
- **No change under `mobile/` but the regenerated binding.** The connect
  screen already sends `CreateAccount` only with no account.
- **Do not edit the SC chart's `Open` transition, its bootstrap note, or
  the drop's edge** (`:2758-2779` but the refusal line) — T035 rewrites
  those lines. Touch only the "takes" and refusal lines.
- **Do not touch `tests/session.rs` outside the refusal tests, their
  helpers and `account_commands()`.** T031 edits `:1463` (S18); T035
  rewrites the bootstrap test (`:785-815`) and adds its own. If
  `dropped_by_the_server` is reused, do not change it.
- **Nothing under `tests/support/`, and not `fake_server.rs`.** They are
  shared by most of the core's tests, and `names()` with `peek()` already
  read every secret-store entry with its value.
- **No live test.** The fake server shows every case here.

## Definition of done

Product checks:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile && fvm flutter analyze
```

`fvm flutter analyze` is there because the regenerated Dart is analysed
with the app; no Dart code is written by hand.

A core message: **no shape changes.** `Command`, `Reply`, `Failure` and
`CoreEvent` keep every variant and field. The reply to `CreateAccount`
while open changes from `AccountCreated` to
`Refused { AccountAlreadyOpen }`, and one doc comment changes, which the
generated Dart carries.

Assumptions about the tree:

- `out_of_phase` is the only phase check, and `serve` calls it before
  `parks` and `dispatch_now`.
- No test and no shell sends `CreateAccount` while an account is open:
  `golden_path.rs`, `live_session.rs` and `tests/session.rs` send it from
  `NoAccount`; `connect_screen.dart` is shown only in `NoAccount`
  (`mobile/lib/main.dart:286`).
- `FakeSecureStore::names()` and `peek()` are public and read the whole
  store.
- A second `rusqlite::Connection` on the device's database can read it
  while a session holds it open (as `refuse_writes_of` does).
- `FakeServer::requests()` logs every request the session sends.
- The generator in `doc/toolbox.md` is installed at the pinned version.

## Shared with tasks in flight

```yaml
T035 (ready):
  session.rs — T035 changes open() and the drop, not out_of_phase
  messages.rs doc comments, and both regenerate the Flutter binding:
    the second to land regenerates on top of the first
  tests/session.rs — T035 rewrites the bootstrap test and adds its own
  application-api.md SC chart :2740-2760 — T035 rewrites the Open
    transition and the drop; T036 changes the "takes" and refusal lines
    beside them
  Running T036 after T035 lands avoids the overlap; it is not a
    dependency
T031 (executing):
  tests/session.rs :1463 (S18) only
  application-api.md, the Start row of "Start settles the phase" (S19),
    which T036 does not touch
T034 (executing):
  tests/application_view.rs — not touched here
```

## Risks

- **A claim that cannot fail.** On a device that holds nothing, "nothing
  moved" passes whatever the gate does. Step 4 is what shows each case
  can fail; a case that cannot be made to fail is said so in the result,
  not dropped silently.
- **The database snapshot reads something that moves without a write.**
  If a read on the second connection sees a change on a refused command
  (a WAL checkpoint, a schema read), the comparison is over rows, not
  pages; a difference that is not a row is a finding for the log.
- **T035 lands first and moves the lines named here.** The line numbers
  in this plan are from `ce56ee9c`; the symbols are what count.
- **A shell that relies on `CreateAccount` while open appears.** None
  does today (assumption above). The web shell (F099, v2.2) would meet
  the refusal and the API page that says so.
