# T038 — plan

## Open to veto

Closed by the preparer under a lead; the maintainer has not seen them.

| # | Question | Default taken | Why |
| --- | --- | --- | --- |
| 1 | Does the server's `current` stay as a second check beside the id? | No. With an id held, the guard reads the id alone. | "Either says so" would refuse revoking another device the server mis-flags, which is the core fooled by the flag in the other direction. |
| 2 | What does the guard do when the database holds no id of its own (after a move to another account)? | Fall back to the server's flag, as today. | Refusing every revoke would take the button away from a device that joined a second account; the flag is the only word on it there. |
| 3 | Does `Device.current`, which the screen reads to show "Sign out" or "Remove", become the core's own answer too? | No. It stays the server's flag. | ADR-0019 says the server supplies which row is current. With a wrong flag the screen shows "Remove" on this device, and the core now refuses it with the sentence "This device signs itself out from the account screen." |
| 4 | Does a message or its doc comment change? | No. `messages.rs` is not touched, and the bindings are not regenerated. | The refusal and the list keep their shapes and meaning; three tasks in flight edit `messages.rs`. |
| 5 | Should the backend refuse a device revoking its own row? | No. It keeps answering 204. | F105 (sign-out revokes this device on the server) may use exactly that call; a server refusal is the server's word again. |

## Analysis

What happens today when a person taps the button on this device's row:

```yaml
screen:  mobile/lib/auth/devices_screen.dart:341,353 — the row with
         device.current shows "Sign out"; its tap pops to the account
         screen. RevokeDevice is never sent for it.
         Pinned: "this device is never revoked, it is signed out"
         (mobile/test/auth/devices_screen_test.dart:201, F111).
core:    application/devices.rs:45-63 `revocation` — reads the list,
         finds the row by `id`, refuses ThisDeviceCannotBeRevoked when
         `listing.current`. Pinned:
         a_device_revoked_by_mistake_is_refused_and_nothing_is_revoked
         (tests/application_account.rs:1062, F109).
backend: DeviceController.revoke — DELETE /auth/devices/{row} of the
         caller's own row answers 204 and kills its token. No refusal.
current: DeviceController.list — `it.id == caller.deviceRowId`. Correct
         today; both client guards rest on it.
```

The id this device holds:

```yaml
where:        meta row `device_id` (device.rs DEVICE_ID_KEY)
read without minting: Storage::meta_get, or the engine's `meta` on an
              open account (Account::device_meta goes through it)
do not use:   crate::device::device_id — it mints and writes an id when
              none is stored
exact match:  backend unique (account_id, device_id), so one row per id
none held:    after Enrolment::bind's "another account" arm, which
              clears meta and puts nothing back (account.md, "What a
              rejoin keeps, and what a move clears"; tests/enrolment.rs
              a_move_to_another_account_leaves_no_device_id_for_the_next_enrolment).
              A device dropped by the server reaches it by joining
              another account (F138).
```

The fake server sets `current` from the bearer token
(`keepclone-sync/tests/support/fake_server.rs:926-940`, `list_devices`);
it has no way to answer it wrongly yet.

## Implementation Strategy

1. Give `Account` a crate-private read of the id this device holds, in
   `account/devices.rs`: `None` when the row is absent, never minting.
   It reads the `device_id` meta row directly, not through
   `device_meta`, so a later namespace on the shell's meta
   pass-through (T037) cannot change what it reads.
2. In `application/devices.rs` `revocation`, decide "this device" as:
   the row's `device_id` equals the held id; when no id is held, the
   row's `current`. Keep the order: the list is read first, an unknown
   row is `NoSuchDevice`, then the self check, then the request.
3. Give the fake server a switch that makes its list answer `current`
   wrongly, so a test can name which row it flags.
4. Prove the criteria in `tests/application_account.rs`, beside the
   existing revoke tests.
5. Update the doc comment on `revocation` and the "Devices" section of
   `core/doc/architecture/application-api.md` (:2364-2368): the refusal
   is decided by the id this device holds, and by the server's flag only
   on a database that holds none.

Shapes rejected:

- **Refuse when either the id or the flag says so.** It refuses
  revoking another device the server mis-flags as this one.
- **Derive `DeviceListing.current` from the id in
  `devices_answered`.** It changes what the list tells the screen, which
  ADR-0019 gives to the server, and the guard is the only place the
  answer is load-bearing.
- **Put the id back in `Enrolment::bind`'s move arm** so an id is always
  held. It reverses a documented and pinned enrolment choice about ids
  across accounts; not this task's call.
- **Check in `Account::revoke_device_request` or `revoke_device`.**
  F105 may use those to revoke this device on sign-out.

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/devices.rs:
  the crate-private read of the held id; the doc on
  DeviceListing.current says it is the server's word
core/crates/keepclone-core/src/application/devices.rs:
  `revocation`'s self check and its doc comment
core/crates/keepclone-sync/tests/support/fake_server.rs:
  a switch that makes the device list flag `current` wrongly
core/crates/keepclone-core/tests/application_account.rs:
  the tests for the criteria
core/doc/architecture/application-api.md:
  "Devices", the paragraph at :2364-2368 only
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Add the held-id read to `Account`.
3. Change the self check in `revocation`; update its doc comment.
4. Add the fake server's switch.
5. Tests, each a claim:
   - this device's row, flagged `false` by the server, is refused with
     `ThisDeviceCannotBeRevoked`, and the account still lists it;
   - another device's row, flagged `true`, is revoked and leaves the
     list;
   - on a database holding no id of its own, the row the server flags
     `current` is refused;
   - the existing revoke tests pass unchanged.
6. Update the doc in `application-api.md` and the field doc in
   `account/devices.rs`.
7. Run the product checks.

## Boundaries

- **`application/messages.rs` is not touched**: no variant, field,
  derive or doc comment. A change there regenerates the Flutter binding
  and collides with T031, T035 and T036.
- **`Device.current` and `DeviceListing.current` keep the server's
  value** (ADR-0019). Only the guard changes.
- **Do not call `crate::device::device_id`** from the guard path. It
  mints an id when none is held and writes it; a later enrolment would
  then send an id the account does not list.
- **Do not read the id through `Account::device_meta`** — the shell's
  pass-through, which T037 plans to namespace.
- **`enrolment.rs` and `device.rs` are not touched.** The move arm that
  holds no id is a documented choice.
- **`Account::revoke_device_request`, `revoke_device` and
  `revoke_answered` keep their behaviour.** The guard stays on the
  `RevokeDevice` command.
- **Backend and mobile are not touched.** The screen's "Sign out" row
  and the server's 204 on a self-revoke stay as they are.
- `core/doc/architecture/account.md` is not touched (T031, T035 and T036
  edit it).

## Definition of done

Product checks (core only):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

No binding regeneration: no message changes.

Assumptions about the tree, to check before the first edit:

- The guard is `listing.current` in `revocation`,
  `application/devices.rs`, and nothing else in the core decides
  `ThisDeviceCannotBeRevoked`.
- `Account`'s engine reads the same `meta` table `device.rs` writes
  `device_id` into, and an open account can read it without a write.
- On every database opened through `Enrolment::enrol` against one
  account, the held id equals the `device_id` on this device's row
  (`tests/enrolment.rs` pins this for the first enrolment).
- The fake server's other switches are public functions on
  `FakeServer`, and a test binary that does not call one builds clean
  under clippy's `-D warnings`.
- No task in flight edits `application/devices.rs`, `account/devices.rs`,
  `tests/application_account.rs` or `fake_server.rs`.

## Shared with tasks in flight

```yaml
core/doc/architecture/application-api.md:
  T031, T035, T036 edit other lines. T038 edits only the "Devices"
  paragraph (:2364-2368). Merge by hand if a line number moved.
core/crates/keepclone-sync/tests/support/fake_server.rs:
  no plan in flight edits it; T035 and T036 compile it through
  tests/session.rs. T038 only adds a switch.
not shared:
  messages.rs, session.rs, the bindings — T038 does not touch them.
```

## Risks

- **A database whose held id differs from the id its row carries**, for
  a cause not known here. The guard would then let this device revoke
  itself where the flag would have stopped it. What would show it: a
  test or a live run where the held id is not among
  `enrolled_device_ids` for an open account.
- **The no-id fallback goes untested** because the moved state is hard
  to build through `Installation`. Each criterion needs evidence that
  could fail; the third is not met by reading the code.
- **T037 renames the meta key or moves `device_id`.** The read in step 1
  then needs to follow it; a test of the first criterion fails if it
  does not.
