# Decide whether the phone's backup to Google may carry the person's readable notes

# Abstract

The Android app sets no backup rule. So Android's own backup copies the
notes database, which is readable, and the app log into the person's
Google account backup. Nobody has decided whether that is wanted, and
`doc/security.md` does not say it happens.

Example: a person turns on "Backup by Google One" on their phone, as
most do. Each night the phone uploads `keepclone.sqlite`, with the text
of every note, title, checklist and label, to Google. The keepclone
server never reads that text (ADR-0001); this copy goes to a different
server, outside anything keepclone controls.

# Context

What the tree says (main `f27ca811`):

```yaml
mobile/android/app/src/main/AndroidManifest.xml:
  <application> sets none of allowBackup, fullBackupContent,
  dataExtractionRules; res/xml/ holds only log_share_paths.xml
mobile/lib/main.dart:41-48, 69, 86:
  keepclone.sqlite and app_log.jsonl both sit in
  getApplicationSupportDirectory(), which on Android is filesDir
  (path_provider_android; F157's plan, veto row V11)
core/Cargo.toml:32:
  rusqlite without SQLCipher - the database is plain SQLite
doc/security.md, "On the device":
  "What protects the local database today is the platform, and only
  that"; SQLCipher is "the intent" and "Not built" (F036); it names
  "backups" as one thing SQLCipher would close. Android's auto backup
  is not named anywhere in the doc
```

What the database holds, readable by anyone who has the file:

```yaml
sync_records.document: every record's document (Loro encoding)
note_index:            each closed note as JSON - its text, title,
                       checklist and labels
blob_contents:         pictures, sealed - not readable without the key
not in it:             the keyring, the device token, the server
                       address; those are in the Android keystore
                       (ADR-0008), through flutter_secure_storage
```

What the app log holds: no note text by design (`doc/security.md`, "The
log a person shares carries no content"). It holds times, levels, status
codes, error kinds, counts, record ids and blob hashes. Today it leaves
the phone only when the person shares it; auto backup is a second way
out that the person never chose.

How Android's backup works, from its documentation (not checked on a
device):

```yaml
default:       with no rule, allowBackup is true and Auto Backup copies
               filesDir, the database directory and shared_prefs; it
               skips cacheDir, codeCacheDir and noBackupFilesDir
where it goes: the person's Google Drive, app data, hidden from them
when:          about once a day, idle, charging, on Wi-Fi, if the
               person has backup on
size limit:    25 MB per app; above it, new backups stop and the last
               one stays
encryption:    on Android 9 and later with a screen lock, the backup is
               encrypted with the lock-screen secret, so Google holds
               it but should not be able to read it; without a screen
               lock it is encrypted with keys Google holds
device move:   the same files go to a new phone in Android's
               phone-to-phone transfer; dataExtractionRules (Android 12
               and later) covers both cloud backup and transfer,
               fullBackupContent covers Android 11 and below
```

Google Keep, the reference: its notes live on Google's servers anyway,
so its backup question does not arise. keepclone's promise is the
opposite one, which is why this needs a decision rather than Keep's
default.

Related: `F157` keeps its own upload directory out of backup by putting
it under `noBackupFilesDir` (its V11). It does not change the rule for
the database or the log. `F036` (encrypt the local database) would turn
the backed-up file into ciphertext, but its key would be in the
keystore, which Android does not back up, so a restored copy would be
unreadable. Neither is a dependency: this decision can be taken first.

# Open questions

1. **May a device backup carry the notes?** The maintainer decides. No
   choice is made here.

   | Option | What the person gets | For | Against |
   |---|---|---|---|
   | a. Turn backup off (`allowBackup="false"`) | Nothing of keepclone in the Google backup or a phone-to-phone move. A new phone signs in with the recovery kit and downloads the notes | Simplest; the readable notes go nowhere but the person's devices and, sealed, the server | Notes written offline and never synced are lost with the phone; a phone-to-phone move does not carry the sign-in either |
   | b. Narrow the rule to the settings only (rule files that exclude the database and the log) | The same as (a) for notes; device preferences would travel | Keeps a door open for preferences | Today the only device preferences, the theme mode and the log's level, sit in the keystore through flutter_secure_storage, which does not travel; so the rule would carry nothing usable today, and two rule files must be kept right |
   | c. Leave it and document it | Unchanged: the readable database and the log go to Google when the person has backup on | No work; unsynced notes may survive a lost phone | The notes leave the device to a third party in readable form if there is no screen lock; `doc/security.md` must say so plainly |

2. **What a restored database does today** (assumption, unverified).
   With backup on, a new phone restores `keepclone.sqlite` but not the
   keystore entries it needs. flutter_secure_storage's own README warns
   that its restored entries can fail to decrypt. What the app shows
   then is not known. If the answer is (c), this has to be checked on a
   device.

# Goal

The maintainer has decided whether Android's backup may carry the notes
database and the app log, the decision is recorded, and
`doc/security.md` says what Android's backup does with keepclone's
files.

# Acceptance Criteria

- The decision is taken with the maintainer and recorded: a revision of
  `ADR-0001` or `ADR-0008`, or a record of its own, naming which files
  it covers (the database and its -wal, -shm and -journal, the log,
  shared_prefs).
- `doc/security.md`'s "On the device" says what Android's backup and
  phone-to-phone transfer do with keepclone's files after the decision.
- If the decision changes the manifest, a task follows for the change
  and its device check; this one does not implement it.
- If the answer is (c), open question 2 is answered on a device or
  filed as its own task.

# Evidence

- `mobile/android/app/src/main/AndroidManifest.xml` - no backup
  attribute; `mobile/android/app/src/main/res/xml/` has no rule file
- `mobile/lib/main.dart:41-48`, `:69`, `:86` - both files in the
  support directory
- `mobile/doc/architecture/log.md`, "Two places each record goes" -
  the log sits "beside the database"
- `core/Cargo.toml:32`; `core/doc/architecture/sync.md` (the table
  list) and `core/doc/architecture/storage.md` (`note_index`)
- `doc/security.md`, "On the device" - SQLCipher not built, no word on
  Android's backup
- `F157`'s `30-plan.md`, veto row V11 - `getApplicationSupportDirectory()`
  is `filesDir`, which auto backup includes

Proposed home: a design-sparring round with the maintainer to take the
decision, then a milestone. Placed in no milestone until then.
