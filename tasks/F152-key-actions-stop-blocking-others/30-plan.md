# F152 plan: park the eight key commands at the network

Prepared at `0119513b` (main), after F150 and F151 landed. Under a
lead: every open point is closed by a default, listed below.

## Open to veto

| # | Point | Default taken | Why | Alternative |
|---|---|---|---|---|
| V1 | The Argon2id work in `SetPassphrase` and `RemovePassphrase` | Out of scope. It stays on the actor, in the step that handles the GET's answer. It is measured on the host and on a phone and recorded | Moving it needs a thread or a blocking task. The core links no executor, and a browser worker has no second thread: that is a new mechanism. The person is on the passphrase screen waiting for this same answer | Move the stretch off the actor (a CPU-job port, built for both bindings) |
| V2 | The phone figure | Required: a device step through the existing `cargo ndk` row | `doc/encryption.md` says no phone has measured the settled cost. The host figure alone says little about a phone | Host figure only, phone figure filed for later |
| V3 | `RecoveryKit` (and the other seven) answered after commands sent later | Accepted. All eight go beside the shell's lane, as `Devices` does | Every screen that sends one awaits its reply before it sends the next account command (assumption A4) | Keep `RecoveryKit` in the lane |
| V4 | `ADR-0038` | Not edited (the lead's decision). The sentence in "One writer, and what it serialises" states the rule ("a command whose work is the network") with examples; the key calls fall under the rule, so the sentence stays true. r8, r9 and `built_note` do not change. The design note is not edited | An ADR changes only on the maintainer's word; a sentence that stays true needs no edit | Add the key calls to the examples, on the maintainer's word |
| V5 | One list of off-lane commands in the shell | `BridgeCoreClient` and the test fake `WithholdingCore` read one predicate from `lib/core`, so they cannot drift | Today each keeps its own copy of the three. Each copy would need eight more entries | Two copies, each with eleven entries |
| V6 | The account's async methods (`has_passphrase`, `set_passphrase`, ...) | Kept, with the same signatures, as drivers over the new request and answer halves, as `Account::devices()` is | `account_keys.rs` and `live_account.rs` call them. Keeping them means those tests stay unedited and still prove the replies | Remove them and edit those tests |
| V7 | Sign-out, or the server dropping the device, while a key call is out | As `Devices`/`RevokeDevice` today: the command is answered `Refused { NoAccount }` and its call is dropped. A PUT, POST or DELETE already sent may still land on the server | It is the existing shape. Narrow to reach: the person has to leave the passphrase or keys screen mid-call and press Sign out. Nothing is lost: the passphrase just typed or the recovery code opens the account | Let sign-out wait for a parked write |
| V8 | Two key commands of one device out at once | No guard | No screen sends a second before the first answers (A4). Across two devices the GET and the PUT were never one atomic step | A one-at-a-time guard for the key commands |
| V9 | `Background` and `GoingAway` | They leave a parked key command alone, as they leave `Devices` alone | Only passes are cancelled on the way out; a reply the person waits for should still come | Cancel parked key commands too |
| V10 | `components` in `00-meta.yml` | Should read `core, mobile`. The preparer was limited to the score fields, so this is left to the lead | The shell's lane changes (D3) | — |

## Decisions

### D1 The eight park on their calls, in calls.rs's shape

Each command answers `Answering::Later` and leaves its request with
the application, as `Devices` does. The reply comes when the call's
answer arrives. There is one new `Waiting` variant per step:

```yaml
Passphrase:        GET key material -> Passphrase { set } | NoKeyMaterial
SetPassphrase:     GET key material -> open with the given secret, rewrap
                   (the Argon2id work, V1) -> PUT -> Done
                   (repark under a new ticket, as RevokeDevice does)
RemovePassphrase:  GET -> open -> PUT -> Done (repark)
RestoreKeys:       the body built from the keyring at serve (no stretch:
                   HKDF and one seal) -> POST -> KeysRestored
RecoveryKit:       POST keys -> RecoveryKit (code read from the keyring)
ApiKeys:           GET keys -> ApiKeys
MintApiKey:        POST keys -> ApiKeyMinted
RevokeApiKey:      DELETE keys/<id> -> Done | NoSuchApiKey
```

Each refusal maps as today: `lifecycle.rs`'s `refusal` (four kinds of
its own over the shared mapping). A 401 answers `SignedOut`, which
`Session::arrived` already acts on for a parked reply.

**The secrets wait as `SecretString`.** `current` and `passphrase` are
kept in the parked state as the `SecretString`s the command carried.
They are dropped in the step that uses them. The opened `Keyring` is
dropped in that same step and never parked.

### D2 One list of parked commands in the core

`Session::serve` routes by `parks()`, and `Application::serve` by its
own arms. If the two disagree, a key command goes to `dispatch_now`,
whose `dispatch` drives the call in place: held again, with nothing
to show it. So there is one predicate, in `application/calls.rs`.
`Session` reads it. The `lifecycle::owns` arm in `dispatch_now` goes.

### D3 The shell sends the eight beside its lane

`BridgeCoreClient._answeredByItsCall` holds the three. Without the
eight, the shell's lane waits for a key command's reply before it
hands over the next command, so the clock's `SyncPass` still waits.
The predicate moves to one place in `lib/core` (V5) and names eleven
commands. No screen changes.

### D4 No message change, no binding change

`Command`, `Reply`, `Failure` and `api.rs` do not change. The actor
already keeps any `Later` reply by its parked id
(`actor.rs` `serve`, `answer_the_parked`), and its code does not
change. Only its module doc, which lists the parked commands, is
reworded. No regeneration, so this task needs no build slot of its
own for the bindings.

## Analysis (at 0119513b)

- **The hold in the core.** `Application::dispatch_now`
  (`application.rs:191-199`) sends `lifecycle::owns` commands to
  `lifecycle()` (`lifecycle.rs:39-66`), which awaits
  `Account::has_passphrase`, `set_passphrase`, ... (`account/keys.rs`,
  `account/devices.rs:137-187`). `Session::serve`
  (`session.rs:119-133`) sends only `parks()` (`session.rs:802-809`:
  three commands) to `Application::serve`. Everything else goes to
  `dispatch_now` -> `delegate` -> `Application::dispatch`.
- **The parked shape exists.** `calls.rs`: `serve` parks with
  `park(request, Waiting)`; `command_arrived` turns the answer into a
  reply, or reparks a second call (`DeviceList` -> `Revocation`);
  `take_answers`; `refuse_parked` on sign-out (`session.rs:703`).
  `Account::account_request` and `Account::answered`
  (`keys.rs:247-270`) are the request and answer halves F151 added for
  the device calls.
- **Where the Argon2id runs.** `vault::unlock` stretches only for a
  passphrase wrap, and tries it first whatever was typed
  (`keepclone-crypto/src/vault.rs:69-90`). `vault::with_passphrase`
  stretches once (`vault.rs:94-111`). The recovery wrap is HKDF.
  So: `SetPassphrase` with no passphrase set, 1 stretch; replacing
  one, 2; `RemovePassphrase` with one set, 1; the rest, 0.
- **The shell.** `BridgeCoreClient.send` chains every command but the
  three (`bridge_core_client.dart:144-158`, `162-167`).
  `test/support/withholding_core.dart:113-119` copies the three.
  `test/core/core_client_test.dart:146-182, 220-235` loop over the
  three.
- **Tests that already pin the replies**: `tests/session.rs`
  (`account_commands`, the passphrase, kit and key tests, the refused
  account call at 1634, the secrets test at 1907) and `live_session.rs`,
  through `dispatch`, which drives a parked call in place; and
  `tests/account_keys.rs` and `live_account.rs`, through the account's
  async methods.

## Implementation Strategy

Core first. Add the request and answer halves on the account beside
the async methods, which become drivers over them (V6). Then park the
eight in `calls.rs`, one `Waiting` variant per step, with the repark
for the two-call commands. Then make one parked-command predicate that
`Session` reads (D2), and drop the lifecycle arm from `dispatch_now`.
`lifecycle.rs` keeps the reply and refusal mapping. Then the shell's
one predicate (D3, V5). Then the measurement, the pages and the
records.

Rejected on the way:

- a new mechanism for the CPU work (V1);
- a guard of one key command at a time (V8);
- sending the eight off-lane in the shell without the core parking
  them: the actor would still hold every command behind the call.

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/keys.rs, account/devices.rs:
  request and answer halves for the eight; the async methods drive them
core/crates/keepclone-core/src/application/calls.rs:
  the eight in serve; Waiting variants; command_arrived; the one
  parked-command predicate; module doc
core/crates/keepclone-core/src/application/lifecycle.rs:
  reply and refusal mapping from answers; module doc (no async arm)
core/crates/keepclone-core/src/application/session.rs:
  parks() reads the predicate from calls.rs
core/crates/keepclone-core/src/application.rs:
  dispatch_now loses the lifecycle arm; its doc ("an account's
  lifecycle ... still wait") corrected
core/crates/keepclone-core/tests/session.rs:
  new tests appended (below); no existing test edited
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  the measurement (below)
core/bindings/flutter/src/actor.rs:
  module doc only: which commands park
mobile/lib/core/bridge_core_client.dart:
  the off-lane predicate: one place, eleven commands; its doc
mobile/test/support/withholding_core.dart:
  reads that predicate; its doc
mobile/test/core/core_client_test.dart, withholding_core_test.dart:
  the loops cover the eight
docs: below
```

## Task Checklist

1. Account halves for the eight; drivers over them. Gate: the core's
   three lines, with `account_keys.rs` unedited and green.
2. Park the eight in `calls.rs` (D1), the repark for `SetPassphrase`
   and `RemovePassphrase`, secrets kept as `SecretString`.
3. One parked-command predicate; `Session::serve` and
   `Application::serve` both use it; the lifecycle arm leaves
   `dispatch_now` (D2).
4. The new tests in `session.rs`; show the load-bearing one red at the
   base. Gate: the core's three lines.
5. The shell: one predicate, eleven commands, read by
   `BridgeCoreClient` and `WithholdingCore`; their tests. Gate: the
   mobile lines.
6. The measurement on the host, then on a phone (device step).
7. The pages and records. Then `cairn adr check`, `cairn arch check`.
8. The live tests against a backend of your own. Then `50-result.md`.

### What the tests have to prove (claims, not recipes)

```yaml
load-bearing (tests/session.rs, through Session::serve as the actor
  drives it; red at 0119513b):
  each of the eight answers Later; an Edit to an open note sent while
  its call is out is answered before that call's answer is handed back;
  then the command's reply is the one dispatch gives today
two calls (tests/session.rs): SetPassphrase and RemovePassphrase: an
  Edit is answered while the GET is out and again while the PUT is out
the reply carries its own id (tests/session.rs): two parked commands
  out at once, answered in the opposite order, each reply under the
  parked id its serve named
signed out (tests/session.rs): a 401 on a parked key command's call
  moves the phase to NoAccount { SignedOut } when the answer arrives,
  as a refused account call does today
sign-out while parked (tests/session.rs): SignOut while a key call is
  out answers the parked command Refused { NoAccount }; its late answer
  writes nothing and raises nothing
unchanged (tests/session.rs, account_keys.rs, live_session.rs,
  live_account.rs): every existing test unedited and green; they drive
  the replies and refusals through dispatch and the account's methods
secrets: no_secret_given_or_answered_reaches_any_string_this_api_produces
  unedited and green
shell (test/core/core_client_test.dart): for each of the eight, a
  command sent after it reaches the bindings before it answers; it is
  handed over only after the commands sent before it
fake (test/core/withholding_core_test.dart): for one of the eight, an
  answer sent after it is not held by it
```

### The measurement (printed, not asserted)

What a command waits behind the step that handles the GET's answer:
`SetPassphrase` replacing a passphrase (2 stretches) and setting the
first one (1), and `RemovePassphrase` with one set (1). Release, median
of 3, ms. It lives in `keystroke_over_a_session.rs`, so the two existing
rows run it; the host row's prose names it. The figures go into
`application-api.md` beside the other "what a command waits behind"
figures, and into the result.

### The pages and records

```yaml
core/doc/architecture/application-api.md:
  "What this module does not own": the key commands leave the list of
  commands held to their end (2972-2974) and join the parked list
  (2984-2989); the measurement (V1) with its figures; "Where the code
  is" row for lifecycle.rs
core/doc/architecture/bindings.md: 494 and 576, the parked and
  off-lane lists
core/doc/architecture/attachments.md: 987, "the other parked commands"
core/doc/slices/application/application.md: the lifecycle.rs and
  calls.rs rows
doc/toolbox.md: the keystroke_over_a_session row names the measurement
not edited: the design note (dated); doc/encryption.md's "no phone has
  measured" sentence stays unless the phone figure is the settled
  cost's own measurement, in which case it names the figure and where
  it is recorded
```

## Boundaries

```yaml
messages:     messages.rs, Command, Reply, Failure, api.rs untouched;
              no regeneration (D4)
actor:        actor.rs code untouched; only its module doc changes
wasm:         core/bindings/wasm untouched
replies:      every reply and refusal of the eight as today; the existing
              tests in session.rs, account_keys.rs, live_session.rs and
              live_account.rs not edited (new tests may be appended)
account API:  the async key methods keep their signatures (V6)
crypto:       SETTLED_COST, vault.rs and the crypto crate untouched; the
              Argon2id work stays on the actor (V1); no thread, no
              spawn_blocking, no new port
secrets:      a typed secret is kept parked only as SecretString, never
              as String; the opened Keyring is never parked; the parked
              state gets no Debug that prints a field
parked rules: refuse_parked, the ticket rules, take_call's order
              (passes, then parked commands, then drawings) and
              DRAWINGS_OUT_AT_ONCE unchanged; Background and GoingAway
              do not touch parked commands (V9)
devices:      Devices, RevokeDevice, AttachmentBytes behave as today
no guard:     no one-at-a-time rule for the key commands (V8)
shell:        only the off-lane predicate and its two readers change;
              no screen, no wording, no CoreAccount method changes
adr:          no ADR is edited (V4); ADR-0038's rule already covers the
              key calls; the design note not edited
```

## Definition of done

The product checks. Run each line before the first edit as a baseline,
and again at the end.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test --release -p keepclone-core --test keystroke_over_a_session -- --ignored --nocapture --test-threads=1
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn adr check
cairn arch check
```

Against a backend of your own (`doc/toolbox.md`, the
`WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project>` row),
not the machine-wide stack:

```sh
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_account --test live_session -- --ignored
```

Device step (a phone, through the `cargo ndk` row of `doc/toolbox.md`,
with the measurement's test name in place of
`what_a_view_costs_at_scale`):

```sh
cd core && cargo ndk -t arm64-v8a test --release -p keepclone-core --test keystroke_over_a_session --no-run
adb -s <serial> push <the binary> /data/local/tmp/keystroke_over_a_session
adb -s <serial> shell chmod 755 /data/local/tmp/keystroke_over_a_session
adb -s <serial> shell env TMPDIR=/data/local/tmp /data/local/tmp/keystroke_over_a_session <the measurement> --ignored --exact --nocapture --test-threads=1
```

No emulator or app check: the core test proves the actor serves
meanwhile, and the shell test proves the lane does not wait.

### Assumptions about the tree (check before the first edit)

```yaml
A1: Session::serve routes by parks() (session.rs:802), and only those
    three reach Application::serve; the eight go through dispatch_now
A2: Account::account_request and Account::answered exist (keys.rs:247-270)
    and the eight's calls can be built from them
A3: the off-lane commands are named in two places in mobile:
    bridge_core_client.dart _answeredByItsCall and
    withholding_core.dart _besideTheOrder; nowhere else in lib/ or test/
A4: every caller of the eight in mobile/lib awaits the reply before it
    sends the next account command: devices_screen.dart (_load,
    _revokeKey, _keyForANewDevice), passphrase_screen.dart (_load,
    _save, _remove), account_screen.dart (_load, the restore),
    offer_recovery_kit.dart, show_recovery_kit.dart
A5: no core test outside session.rs and live_session.rs sends one of
    the eight as a Command; account_keys.rs and live_account.rs call
    the account's methods
A6: keystroke_over_a_session.rs's fixture can reach the key material
    on its fake server; if not, the measurement times the same step
    through the account, and the log says so
```

## Risks

```yaml
routing_drift: a key command left out of the one predicate is driven
  in place and held again, silently. Shown by: the load-bearing test,
  which goes through Session::serve
stretch_on_a_phone: the step with two stretches may hold the actor for
  seconds on a phone. Only the clock's pass and a note opened right
  after wait for it; the person waits on the same screen. Shown by: the
  phone figure. The lead decides whether it becomes a task
write_then_sign_out: V7. A PUT, POST or DELETE already sent can land
  after the command was answered NoAccount. Shown by: the sign-out test
  (the reply), not the server's side
two_at_once: V8. Two SetPassphrase from one device would both GET then
  both PUT, the last one winning. Shown by: A4 (no screen sends them)
fake_drift: the mobile fake and the bridge client name different
  commands. Closed by V5
```
