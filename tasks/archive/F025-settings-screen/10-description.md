# Settings screen

# Abstract

Three settings exist only as constructor defaults

# Context

There is no settings screen at all, and the drawer tile is disabled.

Three values are hardcoded and each was written down as a future setting:
the trash window (`NoteService`'s `Duration(days: 7)`, which ADR-0013 and
`doc/architecture.md` both call a constant "until there is a settings screen
to change it"), the snapshot cadence (`SnapshotQueue`'s
`Duration(seconds: 5)`, which ADR-0016 calls "a future setting, defaulting
to 5s"), and the theme (`ThemeMode.system`, hardcoded in `app.dart`).

The settings record already exists and syncs, so the two account settings
are new fields on a mechanism that is built, not a new mechanism.

# Goal

Give the three values a screen, reached from the drawer tile.

The trash window and the snapshot cadence become fields on the settings
record and sync with the account. The light/dark override does **not**: it
is a device preference, like Keep's, so a phone can be dark while a desktop
is light, and it lives in local key-value storage that survives sign-out.

# Acceptance Criteria

- The drawer's Settings tile opens a settings screen; the tile is no longer
  disabled.
- The trash window is a setting. `NoteService` reads the stored value rather
  than a constructor constant, the default is 7 days, and changing it queues
  a settings record.
- Shortening the trash window past notes already in the trash asks first,
  naming how many notes it would make due for purge now. Cancelling leaves
  the window unchanged.
- The snapshot cadence is a setting. `SnapshotQueue` debounces by the stored
  value, the default is 5s, and changing it queues a settings record. It is
  the snapshot debounce, not `SyncModule`'s poll interval.
- Both survive a round trip through the settings record: a value set on one
  device arrives on another through ordinary sync, and a snapshot that omits
  either leaves this device's own alone rather than clearing it.
- The light/dark override is device-local: it appears in no payload, it
  survives signing out, and `MaterialApp.themeMode` follows it without a
  restart.
- The settings record is still not written until something changes it. An
  account that has never opened this screen has no settings row and nothing
  to push (`doc/security.md`).
- The screen has a cubit, per `T013`.
- Docs: ADR-0013 and `doc/architecture.md` call the trash window a setting
  rather than a constant; ADR-0016 records the cadence as built rather than
  future; `doc/architecture.md` and `frontend/doc/architecture.md` list the
  two new settings fields and state that the theme is deliberately not one.
- ADR-0027 §3 is revisited. It says settings may "proceed" on a fork because
  its fields are "write-once or monotonic in practice", and asks to revisit
  "if settings grows fields where it would not be". This task grows exactly
  those fields; the ADR must say what now holds and why.

# Evidence

- ADR-0016:18 — "The interval is a future setting, defaulting to 5s"
- ADR-0013:20-28 — the trash period, "not one until a settings screen exists
  to change it"
- ADR-0027:78-81 — settings forks "proceed"; revisit when it grows fields
- `doc/architecture.md`:424-425 — "a client-side constant until there is a
  settings screen to change it"
- `snapshot_queue.dart`:63 — the cadence, not `sync_engine.dart`
- `note_service.dart`:45 — `Duration trashRetention = const Duration(days: 7)`
- `app.dart`:194 — `themeMode: ThemeMode.system`
- `app_drawer.dart`:97-102 — the disabled tile
