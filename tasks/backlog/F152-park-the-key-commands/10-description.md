# Park the passphrase, recovery-kit and API-key commands at the network

# Abstract

`F150` parks the transfer pass at the network and `F151` the record
pass, `Devices`, `RevokeDevice` and `AttachmentBytes`. The eight key
commands the account screen sends — `Passphrase`, `SetPassphrase`,
`RemovePassphrase`, `RestoreKeys`, `RecoveryKit`, `ApiKeys`,
`MintApiKey`, `RevokeApiKey` — still await their calls inside the
actor's dispatch, so each holds every other command for its round
trip. `ADR-0038`'s "One writer" section and the design note that
produced `F150`/`F151` do not list them among the commands that park.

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

## Open questions

- `SetPassphrase` and a `current` passphrase unwrap run Argon2id at
  `SETTLED_COST`, CPU on the actor, which parking the call does not
  move. Is that hold in scope (a blocking task off the actor), or
  measured first?
- `RecoveryKit` answers the kit with a freshly minted key: parked, its
  answer comes after commands sent later. Does the account screen care
  about the order (it awaits the reply)?
- Does `ADR-0038`'s list take the key commands by a revision entry, or
  is "a command whose work is the network" already the rule and the list
  only examples (then the design note, not the ADR, is the stale page)?

# Goal

No key command holds the core across its network call: the actor
serves other commands while one is out, as it does for `Devices` and
`RevokeDevice` after `F151`, and the records that list what parks say
so.

# Acceptance Criteria

- Each of the eight commands is parked in `F151`'s shape: the ordered
  lane answers other commands while its call is out, and its reply
  arrives when the call does (today's replies and refusals unchanged).
- A bindings-level or application test holds one key command's call
  and shows an `Edit` answered meanwhile; red before the change.
- The Argon2id question is answered in the task, either in scope with a
  test or recorded as out of it with a measured figure.
- `ADR-0038`'s "One writer" list (a revision entry if the maintainer
  rules it a change) and `core/doc/architecture/application-api.md`
  name the key commands among the parked ones.
- The core gate in `core/CLAUDE.md` is clean; bindings regenerated if a
  message changed.

# Evidence

- `core/crates/keepclone-core/src/application/lifecycle.rs:21-65`,
  `account/keys.rs:48-133`, `account/devices.rs:91-131` (at d4517683)
- `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:345-348`
- `doc/design-notes/2026-09-26-sync-off-the-command-path.md:247-256`
- `F151`'s `30-plan.md`, boundaries ("keys: … stay held (a finding, not
  this task)") and D7 (the shape for `Devices`/`RevokeDevice`)
- Depends on `F151`: the parked shape for a one-call command lands there
