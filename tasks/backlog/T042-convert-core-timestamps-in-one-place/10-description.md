# Convert the core's timestamps in one place in the app

# Abstract

The core hands the app times as 64-bit numbers, which arrive as a plain
`int` on a phone but as a `BigInt` on the web, and three files in
`mobile/lib/sync` read them directly. That is correct on Android, but a
web build would get each of them wrong, and every later screen that
reads a time would be one more place to convert. One place in the app
should convert them, so nothing above it sees the bridge's type.

# Context

The core answers absolute millisecond timestamps as `i64`, deliberately:
`ADR-0032` §7 keeps anything that moves with the clock off the status, so
the shell subtracts and a republish five seconds later is a no-op.

```yaml
i64 on the API:
  Status.last_synced_at
  Schedule.next_pass_at, next_transfer_at, next_status_change_at
what frb hands Dart:
  PlatformInt64 — int natively, BigInt on a web build
```

The fields are few and they are all read by the same kind of code — a
timer and a "last synced" line. One place in `mobile/lib/core` should
turn a `PlatformInt64` into whatever the shell wants (a `DateTime`, or
an `int` of millis) and nothing above it should see the bridge type. The
alternative is the conversion appearing in `F115`'s timer, `F115`'s
status line and anything later that reads a timestamp, with a web build
being where a missed one shows up.

The call sites now exist (`F115`, on `main` at f91e505), and each reads
the bridge type raw. On Android, the one target `mobile/` builds, it is
an `int`, so they compile and are correct; a web build would make each
one a `BigInt` in an `int` slot:

```yaml
mobile/lib/sync/sync_clock.dart:175-177:
  Schedule.nextPassAt, nextTransferAt, nextStatusChangeAt
mobile/lib/sync/sync_screen.dart:188:
  Schedule.nextPassAt into the next-pass line's `int? _at`
mobile/lib/sync/sync_words.dart:53,77,219,246:
  Status.lastSyncedAt, four reads
```

The rule this task was filed to set before the first call site is now a
conversion to pull under these three files. Two more `PlatformInt64`
fields cross (`updatedAt` on the editor's note, `QuarantinedRow.seq`)
and nothing in `mobile/lib` reads them yet.

# Goal

`PlatformInt64` appears in one Dart file, and every screen reads a type
the shell chose.

# Acceptance Criteria

- One place in `mobile/lib/core` converts every `i64` the core answers,
  and nothing above it names `PlatformInt64` or `BigInt`.
- A test covers the conversion at both ends of the range a millisecond
  timestamp reaches, including the web representation.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` says where the conversion lives and why it is one place.

# Evidence

- `F110`'s `10-description.md` — the bridge's type mapping and where
  `usize` and `BigInt` were already priced
- `core/doc/architecture/application-api.md` — `Status.last_synced_at`
  and `Schedule`'s three timestamps
- `ADR-0032` §7 — why they are absolute timestamps rather than durations
- `F115` — the unit that first read all four, in the three files above
