# Result

## Taken over by the lead's brief

```yaml
status changes: the lead ran `roady task start T038` and runs `roady task
                review`; no status command was run here, nothing was
                committed in the store.
commit:         committed on the task branch by this session, with the
                lead's permission; no message proposed separately.
                Two commits over 100a68b7; the branch tip is 4e21bade
                (the second carries the round-1 test, the task id in its
                body, no second Closes footer).
escalation:     to the lead, not the maintainer. None was needed.
```

## Commit

```text
fix(core): know this device by its own id before refusing a revoke

The refusal to revoke the device that is asking read the server's
`current` flag on the device list. A server that set it wrongly would
let a person revoke the phone in their hand, or stop them revoking
another device. The core holds the id this device enrolled under; the
guard now compares it with the row's id, and falls back to the flag
only on a database that holds no id (one moved here from another
account without a sign-out). The list a shell sees keeps the flag.

Closes T038
```

## Summary

The guard in `revocation` (`application/devices.rs`) decides "this
device" by comparing the row's `device_id` with the id the database
holds, read through a new crate-private `Account::own_device_id`. With
no id held it uses the server's flag, as before. `DeviceListing.current`
and `Device.current` are untouched. The fake server gained a switch,
`flag_as_current`, that makes its list flag a chosen device whoever
asks.

## Acceptance Criteria

```yaml
1 RevokeDevice on the row with the held device_id is refused, nothing revoked:
  test this_device_is_refused_even_where_the_server_flags_another —
  refused with ThisDeviceCannotBeRevoked, list still has 2 rows. On the
  base guard it fails: "left: Done, right: Refused {
  ThisDeviceCannotBeRevoked }" (application_account.rs:1143).
2 with an id held, the flag changes nothing in either direction:
  this device flagged false -> the test above.
  another device flagged true -> another_device_the_server_flags_as_this_one_is_revoked:
  Reply::Done, only this device left. On the base guard it fails:
  "left: Refused { ThisDeviceCannotBeRevoked }, right: Done" (:1172).
3 no id held -> the flagged row is refused, as today:
  a_database_holding_no_id_refuses_the_row_the_server_flags_current —
  asserts the database holds no id, then the refusal and 2 rows. It
  passes on the base by design (the base is the flag everywhere). Against
  a mutant whose no-id arm answers false it fails: "left: Done, right:
  Refused { ThisDeviceCannotBeRevoked }".
  The other half, that such a database still revokes other devices:
  a_database_holding_no_id_still_revokes_another_device — the other
  device's row, not flagged, is revoked (Done, row gone). Against a
  mutant whose no-id arm answers true it fails: "left: Refused {
  failure: ThisDeviceCannotBeRevoked }, right: Done".
4 the list a shell receives keeps the server's flag:
  both id tests assert the listed `current` is the server's wrong flag
  ("the list keeps the server's wrong flag"). Against a mutant that
  derives DeviceListing.current from the id, both fail on that line.
5 fmt, clippy, test clean:
  see Tests.
```

The existing revoke tests (`a_device_revoked_by_mistake_is_refused_and_nothing_is_revoked`,
`a_command_is_answered_while_each_call_of_a_revocation_is_out`,
`a_revoked_devices_name_comes_back_with_it`) pass unchanged.

## Changes

```yaml
core/crates/keepclone-core/src/account/devices.rs:
  own_device_id, crate-private: the meta row device_id through the
  engine, None when absent, never minted. The doc on
  DeviceListing.current says it is the server's word and what no longer
  rests on it.
core/crates/keepclone-core/src/application/devices.rs:
  revocation calls is_this_device: the held id against the row's
  device_id; the flag only when no id is held. Doc comments say so.
core/crates/keepclone-sync/tests/support/fake_server.rs:
  flag_as_current(device_id): the device list flags that device, and no
  other, whoever asks.
core/crates/keepclone-core/tests/application_account.rs:
  the four tests above; Installation::moved_beside (a database that
  held another account joins this one without a sign-out) and
  Installation::own_device_id; a listed_row helper.
core/doc/architecture/application-api.md:
  "Devices", the paragraph on the refusal: the id decides, the flag only
  without one, and the row's current stays the server's.
```

## Tests

```yaml
cd core && cargo fmt --check:                        clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test:                               clean at ed6e325c;
                                                     98 test binaries ok,
                                                     0 failed
cd core && cargo test -p keepclone-core --test application_account:
                                                     at 4e21bade, 44 passed,
                                                     0 failed
fmt, clippy and cairn arch check:                    clean again at 4e21bade
cairn arch check (root):                             no findings
by hand / device:                                    none; no shell change
```

## Documentation

Updated: the "Devices" paragraph of `application-api.md`, the doc comments
on `revocation`, `is_this_device`, `own_device_id` and
`DeviceListing.current`.

Left alone, by the Boundaries: `messages.rs` (the `Device.current` doc
still reads "Whether this is the device asking"; it is the server's flag
and stays true for the list), `account.md`, the bindings, `device.rs`,
`enrolment.rs`, backend and mobile.

## Follow-up

None filed.

## Noticed

- `Device.current`'s doc in `messages.rs` could say it is the server's
  word, as `DeviceListing.current` now does; left for whoever next edits
  `messages.rs`, which this task may not touch.

Tip after the lead's rebase onto 6aaa2ebd: `8ce89dee` (two commits, the same change as 4e21bade).
