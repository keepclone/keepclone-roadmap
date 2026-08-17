# Execution Log

## 2026-08-14 — agent — context and plan

Read the task, `schema.yml` and `instructions.md`. Checked the ordering
note in the migrated plan: B003 and F002 are both `done`, so the doc can
be written once rather than twice.

Verified the shipped state before touching prose:

- `sync_module.dart:356` constructs `Aead1SyncCodec`. `PlaintextSyncCodec`
  survives in `frontend/test/` and as the `enc: "none"` decode branch at
  `sync_codec.dart:159` — test-only in the sense the task means.
- `record_ids.dart` derives from `id_key`; `KeyMaterialService` stores one
  opaque string per account at `/account/key-material`.
- `doc/encryption.md` already says all of this correctly. It needs no
  change and is the right target for the security doc's pointers.

Repo-wide grep for `enc: "none"` and for the hosted-user advice: the only
stale places are `doc/security.md:9-14,238,253` and
`frontend/doc/architecture.md:1191`. `doc/architecture.md:148`,
`doc/encryption.md` and `ADR-0005:70` describe the legacy value
correctly and were left alone.

Two facts the doc never recorded, found while checking rather than
inherited from the task: the key material document gains a second wrap
when a passphrase is set, which its size reveals; and
`account_key_material` cannot be regenerated from a recovery code, so a
partial restore strands the account (`AuthService._unlockOrCreateKeys`
would adopt with a fresh keyring). Both go in — the task asks for
accuracy, and deleting only the pessimistic claims would not be that.

Rewrote `30-plan.md` against the code. Next: edit the two docs.

## 2026-08-14 — agent — implementation

`doc/security.md`:

- Status callout now says the envelope, the blind server and key
  management are all built, and points at `encryption.md` for the format
  rather than quoting a plaintext envelope.
- "What the server knows" gained the passphrase-wrap size leak.
- The keychain paragraph in Authentication now says what actually stands
  between today and a locked app that still syncs: the cursor bug is
  fixed (ADR-0024), the gate itself is unbuilt.
- "Still to build" lost the key management entry and gained the honest
  rotation line from `encryption.md`'s table. Encryption at rest (F036),
  integrity (U005) and the decrypting replica all survive unchanged.
- "For people running this" lost both `enc: "none"` lines. The backup
  advice is now about ciphertext and about `account_key_material`.

`frontend/doc/architecture.md`: the sync module's envelope paragraph
described `{"v":1,"enc":"none","data":…}` as what the client writes and
e2ee as a later client-only change. It now names the `aead-1` envelope
and the record id bound as AAD, and points at the crypto section further
down the same file. The `UnreadableContent` half of the paragraph was
already correct and is unchanged.

## 2026-08-14 — agent — validation

Checked every surviving claim in `doc/security.md` against the code
rather than against the previous prose. Notes on the three that needed
looking up:

- "Both are 256 random bits stored as a SHA-256 hash" — `AccountKeyService`
  and `DeviceService` both hash with SHA-256; unchanged by this task.
- The settings record's two user-changeable fields — still the trash
  window and the snapshot cadence.
- Registration open by default — `RegistrationProperties` still defaults
  to open.

Two claims turned out to need a small correction rather than a check:

- The registration property was written as `account.registration.open`.
  `RegistrationProperties` binds `keepclone.account.registration`, so the
  key an operator would copy out of the doc was wrong. Fixed.
- The heading "What the server knows even when everything is encrypted"
  was phrased for a future state. Everything is encrypted now, so it
  reads as a hypothetical; it is "What the server knows anyway".

`fvm flutter analyze` first reported 25 errors, all of them missing
`_gen/` output — `_gen/` is gitignored and build_runner had not been run
in this working copy. After
`fvm dart run build_runner build --delete-conflicting-outputs`, analyze
is clean and `fvm flutter test` is 808 passing. Neither has anything to
do with this change, which touches no code; recorded because the first
analyze run looks alarming out of context. No backend change, so no
Gradle run.

Wrote `50-result.md`, set status to `review`.
