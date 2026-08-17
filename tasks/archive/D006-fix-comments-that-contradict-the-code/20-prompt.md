# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Rewrite the comments named in this row so they describe what the code does.
In auth_service.dart and keyring_store.dart, describe what the separate
keychain entries enable and point at doc/encryption.md's quarantine
paragraph for why locked-but-syncing is deferred - do not claim the app
syncs while locked. Re-anchor the architecture.md citations in
document_repository.dart and app_database.dart to text that actually exists
in frontend/doc/architecture.md, or drop the quotation marks and keep the
sentence as the code's own claim. Move the orphaned KDoc block in
SyncService.kt down onto purgeSnapshots.
