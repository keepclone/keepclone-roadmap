# Keep a damaged settings record from stopping every sync and every edit

# Abstract

If the account's settings stored on this phone are damaged so that they
cannot be read, the app shows "This device's settings could not be
read." where the notes list should be, every note edit is refused and
every sync fails. Try again and Sync now never cure it, so the phone
stays stuck, with every note on it out of reach, until its data is
cleared. Settings that cannot be read should cost the phone its
settings only until the next sync brings the account's copy back.

# Context

Found in `F126`'s execution, 2026-09-27 (its `50-result.md`, Findings,
4: "A settings record that will not decode refuses every sync pass").
F126's test spoiled the stored settings bytes through a second
connection to the database file; the test has since gone with the trash
window setting, but the readers below are unchanged.

Read at cac8f57f. Every reader decodes the stored settings document
with `MapRecord::from_local(...)?`, so bytes that will not decode are an
error (`SyncError::LocalDocument`, then `AccountError::Record`), never
the default an absent record gets:

```yaml
the sync crate:
  engine.rs:1559 cadence_millis      every write of a record (checked.rs
                                     Writing::records), and engine.rs
                                     948, 981 (a picture added or taken
                                     off): every note edit is refused
  fetch.rs:238 stored_settings       pass step 6 (account_records.rs:61
                                     keep_account_records) and a
                                     tombstone's merge (account_records
                                     .rs:187): every pass is refused
  apply.rs:544 import                a pulled settings row merges into
                                     the stored document: refused too
  engine.rs:647 read_map             the facade's reads, below
the facade:
  account.rs:581 settings_record     snapshot_cadence_seconds,
                                     recovery_kit_saved, device_names,
                                     labels_view (account/labels.rs:325)
  application/settings.rs:179        Command::Settings is refused
  application.rs:411, 826            every view's projection reads the
                                     labels through the settings: the
                                     list cannot be read
  application/editor.rs:289          a note does not open in the editor
the shell:
  mobile/lib/notes/list/notes_list_screen.dart:196-212, 938-943
    the list reads Settings first; refused, it shows "This device's
    settings could not be read." and Try again, which reads it again
the sync status:
  application/sync.rs:296 refused    AccountError::Record is a fault on
                                     this device: health Blocked, remedy
                                     SyncNow, and past the first window
                                     the headline "Changes made here have
                                     not reached the server" or "Sync has
                                     not finished on this phone", with
                                     the report-it sentence
```

**Why it does not heal.** A pulled row that cannot be applied is held in
the quarantine (ADR-0024), so the stored document is one this device
wrote or merged. A pull merges into it, which needs it decoded first, and
a local write merges into it too. Nothing replaces it, and nothing
leaves the device either.

Decided:

- **How the bytes come to not decode.** SQLite commits a transaction
  whole, so a write cut short leaves the old document, not half a new
  one. What remains is a fault in the stored page (SQLite keeps no
  checksum), or a defect in this build's export or merge that writes
  bytes it cannot read back. Neither has a path this task can close, so
  this is a rare fault to survive. A storage fault proper (an I/O or
  full-disk error) is a `StorageError`, not a decode error, and is not
  this case (ADR-0024 §5).
- **Fall back, and repair.** Reads answer as for an absent record, so
  the list, the editor and every edit work at once. The next pass that
  reaches the server replaces the stored document with every row the
  account holds of the record, as a fresh device's first fetch does.
  Fall-back alone would leave settings writes refused for good and the
  labels hidden for good; repair alone would leave an offline phone
  stuck until it is online.
- **What is kept, and what goes.** The server keeps every row of the
  record, opaque, as always (ADR-0001), and that is what the replacement
  is built from. The damaged bytes stay stored and nothing on this
  device writes over them until the account's copy replaces them. A
  settings change this device had not yet delivered is lost with them:
  this build cannot read it, and the record has no copy a person could
  review, as a note has (ADR-0013's copies are notes). The loss is said
  in the person's log, never on a screen; see the plan's veto table.
- **What the person sees.** No new words. The list draws, notes open
  and edits are accepted. The settings screen shows the defaults until
  the replacement arrives, and a change made there meanwhile is refused
  with the words that screen already has. The sync screen shows what
  the pass ended in, as for any pass.

# Goal

A settings record this device cannot decode costs the device its
settings until the next sync that reaches the server, never its notes,
its edits or its sync.

# Acceptance Criteria

- With the stored settings document unreadable, the settings a shell
  reads answer the defaults, the list draws, a note edit is accepted and
  sealed on the host's cadence, and the next pass ends `Completed` and
  pushes it.
- While the document is unreadable, nothing on this device writes over
  it: a settings write is refused, and no pass applies a row onto it.
- The next pass that reaches the server replaces it with what the
  account holds, so the account's settings, labels and device names read
  again on this device; a setting changed here afterwards reaches the
  account's other devices. An account holding no settings row leaves
  the record absent, and the next settings write creates it.
- A storage fault met while reading the settings record still refuses
  the pass, as today.
- The person's log says, once, that this device's settings could not be
  read and are being replaced from the account, and carries no content.
- `core/doc/architecture/sync.md` (where the cadence is described) and
  `doc/architecture/account-records.md` say what an unreadable settings
  record reads as, how it is replaced, and why.

# Evidence

- `F126`'s `50-result.md`, Findings, 4, 2026-09-27
- The readers above, at cac8f57f
- `ADR-0024` — a pulled row that cannot be applied is held, so the
  stored document is never a pulled one that failed; §5, a fault of the
  device is not quarantined
- `application/settings.rs:153-155` — the device's own settings already
  fall back when they cannot be read: "A list drawn in the wrong order
  is a nuisance; a list that will not draw is not."
