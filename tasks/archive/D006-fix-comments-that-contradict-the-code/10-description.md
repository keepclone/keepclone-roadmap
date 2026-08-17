# Fix code comments that describe behaviour the code does not have

# Abstract

Comments contradict the code they sit on

# Context

AuthService.keyring and KeyringStore both say a keyring-less session still
syncs and collects ciphertext, while app.dart routes exactly that state to
the login gate and encryption.md says the locked-but-syncing behaviour is
not built. DocumentRepository and AppDatabase quote architecture.md
sentences that live only in the superseded v1 brief or in no document at
all. A KDoc block in SyncService documents purgeSnapshots but sits above
fetchRecords, and it is the only record of why the purge exists.

# Goal

Rewrite or re-anchor each.

# Acceptance Criteria

- No comment claims the app syncs while the keyring is absent.
- Quoted architecture.md sentences either exist in that document or the
  quotation marks are dropped and the sentence stands as the code's own
  claim.
- SyncService's purge KDoc sits on purgeSnapshots.

# Evidence

- architecture-and-drift-review.md B3/C4/C5
- auth_service.dart:65-80
- keyring_store.dart:7-18
- document_repository.dart:6-8
- SyncService.kt:145-188
