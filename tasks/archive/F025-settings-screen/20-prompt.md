# Execution prompt — F025 Settings screen

Build the settings screen and turn three hardcoded values into settings.
Read `10-description.md` and `30-plan.md` first; the plan already names the
files and the order.

## What is already decided

Do not reopen these. They were put to the user during preparation.

1. **The theme override is device-local, not synced.** It goes in
   `KeyValueEntries` and survives sign-out, like the device id. It appears
   in no record payload. Google Keep's theme is per-device, and a phone
   forced to a desktop's theme is the wrong behaviour.
2. **The trash window and the snapshot cadence sync**, as fields on the
   existing settings record.
3. **Shortening the trash window asks first**, naming how many trashed notes
   it would make due for purge now. Cancelling changes nothing.
4. **All three ship in this task.**
5. **The cadence is `SnapshotQueue`'s debounce**, the one ADR-0016 names —
   *not* `SyncModule`'s `interval`, which is the sync poll and happens to
   also be 5s. Getting this wrong is the easiest mistake here.

## Constraints that will bite

- **The settings record must stay lazily written.** A record that exists
  from an account's first moment is its lowest surviving sequence and
  therefore the easiest to point at (`doc/security.md`,
  `settings_snapshot.dart`). Reading a setting must never create the row;
  only a user changing one may.
- **`SnapshotQueue` is built in `main.dart`, before any module exists**, so
  it cannot take `SettingsService` in its constructor. Install the cadence
  the way `RecordGateway` installs `assembleWith`.
- **`clearAccountData()` wipes every table but the device id row.** The
  theme preference has to be exempted, or signing out resets it.
- **The new payload fields are additive**, so `payloadGeneration` stays 1
  (ADR-0026). An absent field means "leave this device's own alone", exactly
  like the existing pointers — a build predating them must not wipe the
  account's.
- **Use one name across layers**: `trashWindow` / `trash_window_days`. The
  code currently says `trashRetention` and the docs say "trash window";
  rename the code.

## Out of scope

- The Trash screen itself (`F011`), Help & feedback, and every other
  disabled drawer tile.
- Folding Account, Devices or Records-needing-attention into this screen.
  They keep their current entry points.
- Round-tripping unknown payload fields. It is not implemented anywhere
  today and is not this task's job.
- A new ADR for the device-preference rule. Write it into the architecture
  docs; ADR-0018 already scopes the settings record to *the account's*
  settings, so naming the boundary is description, not a new decision.

## Definition of done

Every acceptance criterion in `10-description.md`, plus:

- `fvm flutter analyze` clean, `fvm flutter test` green, `fvm dart format .`
  applied.
- Tests for: the default when nothing is stored, a value surviving the
  settings-record round trip, an absent field not clearing a stored one, the
  confirmation on a shortened window, the theme surviving
  `clearAccountData()`, and the drawer tile opening the screen.
- `50-result.md` written, and `40-log.md` appended as you go.
