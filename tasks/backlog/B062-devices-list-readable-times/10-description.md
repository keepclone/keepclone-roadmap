# Show when a device was last seen as a time a person reads

# Abstract

The Devices screen shows `Last seen` and `Created` as the server's raw
ISO timestamps with microseconds, where the old client said how long
ago.

# Context

```yaml
mobile/lib/auth/devices_screen.dart:328-329
  'Last seen ${device.lastSeenAt}'
mobile/lib/auth/devices_screen.dart:352,357
  'Created ${apiKey.createdAt}', and the revoke button's label
frontend/lib/auth/presentation/devices_screen.dart:288-289,310
  'last synced ${_relative(device.lastSeenAt)}'
core/crates/keepclone-core/src/application/messages.rs
  Device.created_at, last_seen_at: String - "Nothing in the core parses
  one, so it crosses as the text it arrived as"
```

A person opening Account → Devices reads
`Last seen 2026-09-22T14:03:11.482913Z`. The old client read
"last synced 3 minutes ago". `T042` is about the core's `i64`
timestamps, not these strings, so it does not cover this.

# Goal

The Devices screen says when each device was last seen and each key
was created the way the old client did.

# Acceptance Criteria

- `Last seen` and `Created`, and the revoke button's semantic label,
  read as a relative or local time, not as the wire's text.
- Text that does not parse is shown as it came, never as an error.
- A test covers a parse, a relative bucket, and an unparseable value.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s device checks on the Galaxy S23
- `mobile/lib/auth/devices_screen.dart:328-357`
- `frontend/lib/auth/presentation/devices_screen.dart:288-310`
