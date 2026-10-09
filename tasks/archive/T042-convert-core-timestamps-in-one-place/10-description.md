# Convert the core's timestamps in one place in the app

# Abstract

The core hands the app its times in three shapes: Unix milliseconds on
the sync status and schedule, Unix seconds on a note, and the server's
own text on a device or an API key. Five places in `mobile/lib` each
turn one shape into a time themselves, and the more sheet multiplies
by 1000 to get there. A developer who reads a note's `updatedAt` the
way the sync words read `lastSyncedAt` shows "Edited 20,000 days ago",
and nothing but a test of that one screen catches it.

# Context

```yaml
what the core answers, and in what unit:
  Status.lastSyncedAt, Status.lastStallAt:          Unix millis
  Schedule.nextPassAt, nextTransferAt,
           nextStatusChangeAt, nextTrashDueAt:      Unix millis
  Note.updatedAt, Note.trashedAt:                   Unix seconds
  Device.createdAt, Device.lastSeenAt,
  ApiKey.createdAt, ApiKey.lastUsedAt:              the server's text,
                                                    unparsed by the core
where mobile/lib turns them into a time (main, 6ee846ce):
  mobile/lib/notes/editor/relative_time.dart:14,39:
    relativeTime / relativeTimeOrDate take int millis and call
    DateTime.fromMillisecondsSinceEpoch
  mobile/lib/sync/sync_words.dart:66,122,151,386:
    lastSyncedAt and lastStallAt handed raw to relativeTime
  mobile/lib/sync/sync_clock.dart:244-247,323:
    the four Schedule instants compared as int, then
    DateTime.fromMillisecondsSinceEpoch
  mobile/lib/sync/sync_screen.dart:270,279-281:
    nextPassAt kept as int, then DateTime.fromMillisecondsSinceEpoch
  mobile/lib/notes/editor/note_editor_screen.dart:937 and
  mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:8,220-222:
    updatedAt / trashedAt as int seconds, then `seconds * 1000`
  mobile/lib/auth/devices_screen.dart:401-405:
    DateTime.tryParse, then back to millis for relativeTimeOrDate
```

Decided: **the reason this task was filed no longer holds.** It was
filed so that a web build of `mobile/` would not read a `PlatformInt64`
as a `BigInt`. `ADR-0038` drops Flutter web: the browser gets the DOM
shell over the core in a worker (`F099`), and `mobile/` builds Android
and later iOS, where `PlatformInt64` is a Dart `int`. What remains is
the three units read at five call sites, which is what this task now
removes. The change of scope is intended.

Decided: **the shell's type for a core time is `DateTime`**, answered
by one getter per time field in one file in `mobile/lib/core`. The
getters add no second set of models: the generated values stay what
every screen reads (`mobile/CLAUDE.md`, "The core is reached through
`lib/core/`").

Decided: **the words take a `DateTime`**, and move into the `shared`
slice. `relativeTime` and `relativeTimeOrDate` say what they say today.
`B062` left both on `int` millis for this task to fold.

Decided: **`B221` stays its own task.** This task changes no word a
person reads; `B221` changes which words old times get and has product
questions of its own. After this task, `B221` is a change of the
function each call site names.

`QuarantinedRow.seq` and `Failure.outOfRange`'s numbers are `i64` and
not times; they are out of scope.

# Goal

Every time the core answers reaches a screen as a `DateTime`, turned
from its unit in one file in `mobile/lib/core`.

# Acceptance Criteria

- One file in `mobile/lib/core` turns each of the twelve time fields
  above into a `DateTime`. Outside it, nothing in `mobile/lib` turns a
  core time into one: no `fromMillisecondsSinceEpoch`, no seconds to
  millis, no parse of a server stamp.
- A server stamp that does not parse still shows as the server's text
  on the devices screen.
- Every sentence that says a time reads as it does today: the sync
  words, "Next sync in …", "Edited …", "Deleted …", and the devices
  screen's rows, the date past a week included.
- Tests show each field's unit is read right, and that a date is the
  local calendar day whatever zone the stamp was written in.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` says where the conversion lives, why it is one place,
  and that the core answers three units.

# Evidence

- `mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart`:
  the units in each field's doc comment (`Note`: "Unix seconds";
  `Schedule`, `Status.lastStallAt`: "Unix millis"; `Device`, `ApiKey`:
  "As the server timestamps it")
- `core/doc/architecture/application-api.md` — `trashed_at` in
  seconds (:905-913), the device stamps kept as text (:2373-2375)
- `ADR-0038` — Flutter web dropped; the browser's shell is the DOM one
- `ADR-0032` §7 — why the status carries instants, not durations
- `B062`'s plan, "How B062 relates to T042": the parse and the `int`
  millis parameter left for this task
- `F141` — the more sheet's `seconds * 1000`
