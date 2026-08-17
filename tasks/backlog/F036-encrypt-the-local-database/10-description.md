# Encrypt the local database

# Abstract

Notes are plaintext at rest on the device

# Context

security.md names on-device encryption as not defended: the local database
holds decrypted notes and anyone with the unlocked device or a backup can
read them.

`security.md:195-197` already states the constraint this has to meet: the
database key must not be biometric-gated, or sync stops while the app is
locked. Sharing a keychain entry with the keyring therefore must not mean
sharing its in-memory lifetime — `F031` drops the keyring on lock and keeps
pulling, which writes to this database, quarantined payloads among them.
One entry, two holding spans.

# Goal

SQLCipher over drift is the standard answer, with the key held in the same
keychain entry the keyring uses. Pairs naturally with the biometric lock,
which is otherwise a UI gate over readable data.

# Acceptance Criteria

- The local database is encrypted at rest.
- The key lives in the same keychain entry the keyring uses.
- A locked device can still write: the database key outlives the keyring in
  memory, so `F031`'s pull-while-locked keeps working, quarantine included.
- doc/security.md's on-device section describes what is now defended.

# Evidence

- security.md:186-196
- security.md:195-197 — the database key must not be biometric-gated
