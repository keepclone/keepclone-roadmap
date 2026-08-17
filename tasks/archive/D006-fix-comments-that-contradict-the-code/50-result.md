# Commit

```
doc: fix code comments that contradict the code

AuthService and KeyringStore told the reader that a device without its
keyring keeps syncing and collects ciphertext, while app.dart routes exactly
that state to the login gate and encryption.md records the locked-but-syncing
behaviour as not built. Three doc comments quoted sentences attributed to
architecture.md that survive only in the superseded v1 brief. And the KDoc
for purgeSnapshots sat above fetchRecords, which has its own.

ADR-0020, ADR-0008 and security.md carried the same locked-but-syncing
sentence in prose. Independent locking is decided and stays decided, so those
now say what the separation makes possible instead of what the client does.

Rewrites each toward what the code does. No behaviour changes.
```

# Summary

Six comments a reader would have believed, plus the three prose sites making
the same claim, corrected in one pass. No source statement, signature or test
changed, so the two suites are a regression check rather than evidence.

The row named five comment sites; a grep for the quotation pattern turned up
a sixth of the same kind in `mock_sync_transport.dart`, and acceptance
criterion 2 is written about quoted `architecture.md` sentences generally, so
it went in too. The prose sites were raised as follow-up and then settled: the
design is not in question, only the tense.

# Changes

`frontend/lib/auth/data/keyring_store.dart`

- The separation of the two keychain entries no longer claims "an app that
  cannot read its keys can still sync — it collects ciphertext it is not yet
  able to render". It now says what the separation buys today: losing one
  entry must not clear the other, so a revocation drops the session and keeps
  the keyring, which is the only thing that can read the notes this device
  never managed to push (ADR-0008's 2026-08-02 revision, ADR-0020).
- A second paragraph names what it does *not* buy yet, and sends the reader
  to `doc/encryption.md` for the cursor argument that makes quarantining
  undecryptable snapshots a prerequisite (task B003).

`frontend/lib/auth/domain/auth_service.dart`

- Class doc: "a device that has a token but no keys can sync and render
  nothing" → can neither read what it pulls nor seal what it writes. Same
  conclusion — enrolment is not finished until both exist — without the false
  premise.
- `keyring` getter: "Null with a live session is a real state, not a broken
  one: the record log still syncs" → it is treated as not enrolled, `app.dart`
  shows the gate, and the recovery kit is the way back. That matches
  `app.dart:82-85`, which is the only reader of this getter that decides
  anything.
- `restore()`: "its absence is not fatal, which is the whole point of keeping
  the two apart" read as license for the same keyring-less session. It now
  says the two are read separately because they are stored separately, and
  leaves the policy to the gate.

`frontend/lib/notes/data/document_repository.dart`

- Re-anchored: `architecture.md: "exactly one central mechanism that applies
  valid changes to local state"` (only in `doc/history/architecture-v1.md:369`)
  → `frontend/doc/architecture.md`, "One funnel", which is where the current
  doc makes this point, about this method.

`frontend/lib/database/app_database.dart`

- Quotation dropped: `architecture.md: "the local database is the source from
  which the UI reads"` exists only at `doc/history/architecture-v1.md:92`, and
  no sentence in the current docs replaces it. The claim stands as the code's
  own — the prompt's second option.

`frontend/lib/sync/domain/mock_sync_transport.dart`

- Same treatment; the quoted sentence is `doc/history/architecture-v1.md:291`.

`backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt`

- The KDoc describing "drops specific versions, never a record's newest one"
  moved from above `fetchRecords` down onto `purgeSnapshots`. It was the only
  record of why that endpoint exists, and `fetchRecords` already had its own
  block directly beneath it. The claim is accurate:
  `ChangeLogStore.purgeSnapshots:238-240` excludes `max(seq)` per `record_id`.

# Tests

- `fvm flutter analyze` — No issues found.
- `fvm flutter test` — 238 passed.
- `./gradlew test` — BUILD SUCCESSFUL (Testcontainers against real Postgres).

# Documentation

Three prose sites carried the same locked-but-syncing sentence the comments
did. The decision behind them stands — independent locking is exactly so a
locked app can go on syncing, and the client is expected to get there — so
the wording changed, not the design. An ADR describes the design; what is
built is tracked on the roadmap.

`doc/adr/0020-key-management.md`

- "so a locked app still syncs" → "which is what lets a locked app go on
  syncing", with the counterfactual that carries the argument: storing the
  two together would make a locked app a signed-out one, and background sync
  behind a biometric gate would stop being expressible.
- Added a `## Revisions` section, its first entry recording the rewording and
  pointing once at where the client stands. The ADR had none before.

`doc/adr/0008-auth-token-in-secure-storage.md`

- Same change inside its 2026-08-02 revision, which is where the claim sat:
  "can still sync" → "can go on syncing … the separation is what keeps that
  possible". Reworded in place rather than given a second entry that would
  only say the first was reworded.

`doc/security.md`

- Line 164's "locked independently so a locked app can still sync" was the
  same claim, and there it read as a defence that exists today. It now says the
  separation is what makes it possible, notes the client does not use it yet,
  and points at `doc/encryption.md`.

No other ADR's reasoning depends on this sentence: `doc/architecture.md:304`
already describes the gate correctly, `doc/encryption.md:224-231` is the
document that records why the behaviour waits, and ADR-0005 mentions
biometrics only as a local-privacy example.

# Follow-up

None.
