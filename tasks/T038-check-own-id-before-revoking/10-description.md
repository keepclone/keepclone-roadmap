# Stop a device revoking itself by checking its own id

# Abstract

The check that keeps a person from revoking the device they are holding
trusts a flag the server sets on the device list. The core holds the id
this device enrolled under, and every row of the list carries one to
compare. A server that set the flag wrongly would let the person remove
the phone in their hand and find it signed out; nothing has seen this
happen. Comparing the two ids makes the answer the core's own.

# Context

`F109` gave a shell the account's devices and a revocation. Today, when
a person taps the button on the row that is this device:

```yaml
1 devices screen:  the row the server flags `current` shows "Sign out",
                   not "Remove", and the tap only goes back to the
                   account screen. No RevokeDevice is sent.
                   (mobile/lib/auth/devices_screen.dart:341,353;
                   test "this device is never revoked, it is signed out",
                   F111)
2 core:            a RevokeDevice naming this device's row reads the list
                   and refuses with ThisDeviceCannotBeRevoked when the
                   row's `current` is true; nothing is sent.
                   (application/devices.rs:59-61; test
                   a_device_revoked_by_mistake_is_refused_and_nothing_is_revoked,
                   F109)
3 backend:         DELETE /auth/devices/{own row} is not refused: 204,
                   and the caller's token stops working at once
                   (DeviceController.revoke). F105 may rely on this.
```

Both client layers key on the server's `current`
(`DeviceController.list`: `it.id == caller.deviceRowId`). That is
correct today. If a server set it wrongly — false on this device's row,
true on another — the screen would show "Remove" on this device, and the
core would send the delete: the device is revoked by its own person.

The core holds its id as the `meta` row `device_id`
(`device.rs`, `DEVICE_ID_KEY`). The server keeps one row per id per
account (`uq_auth_devices_account_device`), so an id match is exact.
One state holds no id: a database that enrolled onto **another account**
without a sign-out. The clear in `Enrolment::bind` drops `meta`, and
nothing is put back, by design (`core/doc/architecture/account.md`,
"What a rejoin keeps, and what a move clears"; pinned by
`a_move_to_another_account_leaves_no_device_id_for_the_next_enrolment`).
A device the server dropped reaches that state by joining another
account (F138). There the core has no id to compare.

Google's own device list (Google Account, Security, Your devices) marks
the device in use as the current session and offers no sign-out for it
from that list; the other devices each have one. This app already
matches that: the screen says "Sign out" on this device and sends the
person to the account screen.

ADR-0019 says the server supplies "which row is current" for the device
list. This task does not contradict it: the list a shell sees keeps the
server's flag; only the guard stops resting on it.

Decided (by the preparer, open to the maintainer's veto — `30-plan.md`):

- With an id held, the guard compares ids and ignores the flag.
- With no id held, the guard falls back to the server's flag, as today.
- `Device.current` on the list stays the server's word. The message
  shapes and their doc comments do not change.
- The backend keeps answering a self-revoke with 204.

# Goal

When this device holds its own id, the refusal to revoke this device is
decided by the core from that id, whatever the server's flag says.

# Acceptance Criteria

- `RevokeDevice` naming the row whose `device_id` is the id this
  database holds is refused with `ThisDeviceCannotBeRevoked`, and
  nothing is revoked.
- With an id held, the server's `current` flag does not change the
  answer in either direction: this device's row flagged `false` is still
  refused, and another device's row flagged `true` is revoked.
- A database that holds no id of its own refuses the row the server
  flags `current`, as it does today.
- The device list a shell receives is unchanged: `current` is still the
  server's flag.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `core/crates/keepclone-core/src/application/devices.rs:45-63` — the
  guard
- `core/crates/keepclone-core/src/account/devices.rs` — the listing it
  reads
- `core/crates/keepclone-core/src/device.rs` — the id this device holds
- `core/crates/keepclone-core/tests/enrolment.rs` —
  `a_move_to_another_account_leaves_no_device_id_for_the_next_enrolment`
- `backend/src/main/kotlin/com/keepclone/backend/auth/DeviceController.kt`
  — how the server sets `current`, and that it lets a device revoke
  itself
- `core/doc/architecture/application-api.md`, "Devices" — the refusal as
  documented
