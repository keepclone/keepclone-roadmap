# Show when a device was last seen as a time a person reads

# Abstract

The Devices screen shows `Last seen`, `Created` and `Last used` as the
server's raw ISO timestamps with microseconds, where the old client
said how long ago. A person looking for the old phone to remove reads
`Last seen 2026-09-22T14:03:11.482913Z` instead of "Last seen 3 days
ago".

# Context

```yaml
mobile/lib/auth/devices_screen.dart (at 3d04d23a):
  312-316  'This device · last seen ${device.lastSeenAt}' /
           'Last seen ${device.lastSeenAt}'
  338      'Created ${apiKey.createdAt}'
  339      'Last used $lastUsed'
  343      semanticLabel 'Revoke the key created ${apiKey.createdAt}'
frontend/lib/auth/presentation/devices_screen.dart:288-315,363-369
  'last synced ${_relative(device.lastSeenAt)}': "3 min ago", "2 h ago",
  "40 d ago" - relative, with no end
mobile/lib/notes/editor/relative_time.dart
  relativeTime: "just now", "N minutes/hours/days ago" - the words of
  "Last synced …" (sync_words.dart) and the editor's "Edited …"
core/crates/keepclone-core/src/application/messages.rs:1826-1830,1911-1914
  ApiKey.created_at, last_used_at; Device.created_at, last_seen_at:
  String - "Nothing in the core parses one, so it crosses as the text
  it arrived as"
backend/doc/architecture/authentication.md:39-43
  last_seen_at is written when a request authenticates, at most once
  per 5 minutes
```

Android's own lists say a time this way: `DateUtils
.getRelativeTimeSpanString` gives "5 minutes ago" … "6 days ago", and
from a week on an abbreviated date, "Sep 12", with the year when it is
not this one. Keep's "Edited …" footer also turns to a date for an old
edit.

`T042` is about the core's `i64` timestamps, not these strings, so it
does not cover this, and this task does not wait for it.

Decided (open to veto, `30-plan.md`): relative words through
`relativeTime` under a week, then the date; "Last seen" keeps its
word; the current device keeps its time; the parse lives in the auth
slice.

# Goal

The Devices screen says when each device was last seen, and when each
key was created and last used, in the words "Last synced …" uses, and
as a date once that is more than a week ago.

# Acceptance Criteria

- `Last seen`, `Created` and `Last used`, and the revoke button's
  semantic label, read "just now", "N minutes/hours/days ago" under a
  week and a local date ("Sep 12"; "Sep 12, 2025" in another year)
  from a week on, never the wire's text.
- Text that does not parse is shown as it came, never as an error.
- "Last synced …", "Edited …", "Deleted …" and "Tried …" say what they
  said before.
- Tests cover a wire-shaped stamp, a relative bucket, the date in this
  year and another, and an unparseable value.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean,
  and `cairn arch check` is clean.

# Evidence

- `F111`'s device checks on the Galaxy S23
- `mobile/lib/auth/devices_screen.dart:312-343`
- `frontend/lib/auth/presentation/devices_screen.dart:288-315`
