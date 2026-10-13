# Let other actions run while a passphrase or API key action waits on the server

# Abstract

Eight actions of the account screen (setting or removing the passphrase,
the recovery kit, API keys) hold the app's core while they wait on the
server, so every other command waits through each one's round trip. In
practice the scheduled sync, and a note opened right after, wait 10
seconds or more on a dead connection; nothing is lost. Syncs, the device
list and picture downloads already let other commands run while they
wait.

# Context

## Where they are held, at d4517683

```yaml
core/crates/keepclone-core/src/application/lifecycle.rs:
  21-34    owns(): the eight commands, one arm group
  39-65    lifecycle(): each arm awaits the account's network call
core/crates/keepclone-core/src/account/keys.rs:
  48-50    has_passphrase: key_material() over the network
  58-72    set_passphrase: opened_material (a GET, then an unwrap), the
           rewrap under the passphrase (vault::with_passphrase,
           SETTLED_COST), replace_key_material (a PUT)
  76-83    remove_passphrase: GET, unwrap, PUT
  91-98    recovery_kit: mint_api_key (a POST)
  113-133  restore_key_material: a POST
core/crates/keepclone-core/src/account/devices.rs:
  91-131   api_keys, mint_api_key, revoke_api_key: one call each
core/bindings/flutter/src/actor.rs:237
           runtime.block_on(dispatched): F150 replaces this with the
           async loop, but a command whose future awaits the network
           inside dispatch still holds the loop until it answers
```

Re-read at `0119513b` (after F150 and F151): the lines above still
hold. Two more places hold these commands:

```yaml
core/crates/keepclone-core/src/application/session.rs:
  parks(): Devices, RevokeDevice, AttachmentBytes only; every other
  command goes to dispatch_now, which awaits the call in place
mobile/lib/core/bridge_core_client.dart:
  _answeredByItsCall(): the same three; every other command waits in
  the shell's lane for the one before it to answer. With the core
  alone parked, the clock's SyncPass still waits here behind a key
  command's reply
```

## What the records say

```yaml
doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:345-348:
  "A command whose work is the network — a sync pass, a transfer pass,
   the device list, a revocation, a picture's bytes — is parked at the
   network and answered outside the ordered lane"
  - "a revocation" reads as RevokeDevice; the key commands are not named,
    so the record is silent on them rather than wrong
doc/design-notes/2026-09-26-sync-off-the-command-path.md:247-256:
  phases 1-3 name the transfer pass, the record pass and the worker;
  no phase names the account's own lifecycle calls
F151 30-plan.md, boundaries:
  "keys: Passphrase, SetPassphrase, RemovePassphrase, RestoreKeys,
   RecoveryKit, ApiKeys, MintApiKey, RevokeApiKey stay held (a finding,
   not this task)"
```

## Why v2.1

The person is on the account screen (passphrase, recovery kit, API
keys) while these run, not in an editor, so a held keystroke is rare.
What they do hold is the schedule's `SyncPass`/`TransferPass` and any
note the person opens right after, for one round trip: 10 s headers
bound on a dead route, the SYN wait before it on a new connection.
Neither is lost; both wait.

## Decided (defaults under a lead, open to veto in `30-plan.md`)

- Decided: the Argon2id work stays on the actor and is out of scope.
  `SetPassphrase` stretches once (twice when it replaces a passphrase)
  and `RemovePassphrase` once when a passphrase is set, at
  `SETTLED_COST`. Parking the call does not move that CPU work. Moving
  it would need a thread or blocking task the core does not have (no
  executor is linked into the core, and a browser worker has no second
  thread). It is measured, on the host and on a phone, and the figure
  is recorded. No phone has measured this cost yet (`doc/encryption.md`).
- Decided: the order does not matter. Every screen that sends one of
  the eight awaits its reply before it sends the next account command
  (`devices_screen.dart`, `passphrase_screen.dart`,
  `account_screen.dart`, `offer_recovery_kit.dart`,
  `show_recovery_kit.dart`). The eight go beside the shell's lane, as
  the device list does.
- Decided: `ADR-0038` already states the rule ("a command whose work
  is the network ... is parked"), and the list after it gives examples.
  The list gains the account's key calls as a body edit. There is no
  revision entry, and r8 and r9 do not change. The design note is
  dated, and it is not edited.

# Goal

No key command holds the core across its network call: the actor
serves other commands while one is out, as it does for `Devices` and
`RevokeDevice` after `F151`, and the records that list what parks say
so.

# Acceptance Criteria

- Each of the eight commands is parked in `F151`'s shape: the core
  answers other commands while the command's call is out, and the
  command's reply arrives when the call's answer does. Today's replies
  and refusals do not change.
- The shell sends the eight beside its ordered lane, as it sends the
  device list. No command sent after one of them waits for its reply.
- A session-level test holds one key command's call and shows an
  `Edit` answered meanwhile. The test is red before the change.
- The Argon2id work is recorded as out of scope, with a measured
  figure from the host and from a phone.
- `core/doc/architecture/application-api.md` names the key commands
  among the parked ones; `ADR-0038`'s rule already covers them and is
  not edited (plan V4).
- The core gate in `core/CLAUDE.md` and the mobile gate are clean. No
  message changes, so the bindings are not regenerated.

# Evidence

- `core/crates/keepclone-core/src/application/lifecycle.rs:21-65`,
  `account/keys.rs:48-133`, `account/devices.rs:91-131` (at d4517683)
- `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:345-348`
- `doc/design-notes/2026-09-26-sync-off-the-command-path.md:247-256`
- `F151`'s `30-plan.md`, boundaries ("keys: … stay held (a finding, not
  this task)") and D7 (the shape for `Devices`/`RevokeDevice`)
- `application/session.rs` `parks()` and
  `mobile/lib/core/bridge_core_client.dart` `_answeredByItsCall()` (at
  0119513b): the three commands that park today
- Depends on `F151` (done): the parked shape for a one-call command
  and a two-call command (`RevokeDevice`) is in `application/calls.rs`
