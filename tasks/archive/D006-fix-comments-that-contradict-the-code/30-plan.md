# Analysis

Position 3 of 34 in the v1 execution order.

Three comments actively contradict the code that the sync and encryption
items are about to change. An hour's work, and it stops the next agent
trusting them.

# Task Checklist

- [x] Rewrite the comments named in this row so they describe what the code
      does.
- [x] In auth_service.dart and keyring_store.dart, describe what the
      separate keychain entries enable and point at doc/encryption.md's
      quarantine paragraph for why locked-but-syncing is deferred - do not
      claim the app syncs while locked.
- [x] Re-anchor the architecture.md citations in document_repository.dart
      and app_database.dart to text that actually exists in
      frontend/doc/architecture.md, or drop the quotation marks and keep the
      sentence as the code's own claim.
- [x] Move the orphaned KDoc block in SyncService.kt down onto
      purgeSnapshots.

Added during execution:

- [x] `mock_sync_transport.dart` carries a third quotation of the same kind,
      also sourced from the v1 brief. Acceptance criterion 2 covers it.
- [x] `auth_service.restore()`'s "its absence is not fatal" reads as license
      for the keyring-less session the gate refuses; rewritten with the
      other two.

# Risks

Two claims that look identical to the ones this task fixes live in ADR-0020
and ADR-0008 rather than in code. Editing an ADR takes a conversation first
(`CLAUDE.md`), so they are recorded as follow-up in `50-result.md` instead of
being swept in.
