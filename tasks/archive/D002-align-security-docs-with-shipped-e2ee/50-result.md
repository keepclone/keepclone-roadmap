# Commit

```
doc(security): say that encryption shipped, and what it still leaves open

security.md described the posture encryption *would* give the system and
said key management was unbuilt: every payload a plaintext envelope, and
an instruction to tell anyone you host for that you can read their notes.
All of it shipped. Records travel as aead-1, the keyring is generated on
the first device, record ids derive from its id_key, and
PlaintextSyncCodec survives only in the tests.

Rewritten against that, without letting it swallow the gaps: encryption
at rest and integrity are still unbuilt and still named, and the doc
gains the two residuals the shipped design actually created -- the key
material document's size says who set a passphrase, and
account_key_material is not derivable from anything a user holds, so a
restore without it strands the account.

frontend/doc/architecture.md described the same plaintext envelope as
what the sync module writes.
```

# Summary

`doc/security.md` was written before key management landed and said so
throughout. The claims it made about the future were right; the claims it
made about today were three releases stale, and the operator advice was
actively harmful — it told hosts to tell their users the server can read
their notes, which stopped being true when `Aead1SyncCodec` was wired in.

This is a documentation-only change. No code, no behaviour, no ADR.

The rule applied throughout: accuracy, not optimism. Deleting only the
pessimistic sentences would have produced a doc that overstates the
system, so two residuals that the shipped design created are now written
down alongside the ones it removed.

# Changes

**`doc/security.md`**

| Was | Is |
|---|---|
| Status: envelope built, key management not; every payload `enc: "none"` | Status: built — `aead-1`, keyring on the first device, ids from `id_key`; `enc: "none"` legal for history only, `PlaintextSyncCodec` test-only |
| "What the server knows even when everything is encrypted" | "What the server knows anyway" — everything is encrypted, so the conditional was a hypothetical |
| Key material "distinguishes nobody" | Still true for having it; the document's *size* now says who set a passphrase, because that adds a second wrap |
| Keychain entries "locked independently … the client does not use that yet" | Separate entries, what a revocation keeps and why; the locked-app gate is unbuilt, but the cursor bug that blocked it is fixed (ADR-0024) |
| Still to build: **key management** | Gone. Replaced by **recovery from an exposed keyring**, which rotation cannot give |
| "With `enc: "none"`, your Postgres holds readable notes" | Postgres holds ciphertext, and nothing the operator runs turns it into notes |
| "Until key management ships, tell users you can read their notes" | Tell them you cannot, and that this cuts both ways: no escrow, no support path |
| — | New: back up `account_key_material` with the log. A restore without it looks keyless, the next device adopts with fresh keys, and everything older stops opening |
| `account.registration.open` | `keepclone.account.registration.open`, which is the key `RegistrationProperties` actually binds |

Unchanged and deliberately so: the three-adversary table, everything under
"What it deliberately does not know", the whole residuals section, the
on-device section, and the integrity and decrypting-replica entries.

**`frontend/doc/architecture.md`** — the sync module's envelope paragraph
named `{"v":1,"enc":"none","data":…}` and called end-to-end encryption a
later client-only change. It now names the `aead-1` envelope and the
record id bound into the seal, says the envelope is *why* turning
encryption on stayed a client-only change, and points at the "Keys"
section further down. The `UnreadableContent` half of the paragraph was
already correct and is untouched.

# Tests

Documentation only, so nothing was added. The suite was run to confirm the
tree is healthy: `fvm flutter analyze` clean, `fvm flutter test` **808
passing**.

One thing for the next person: analyze reports 25 errors on a fresh
checkout until `fvm dart run build_runner build --delete-conflicting-outputs`
runs, because `frontend/lib/_gen/` is gitignored. Nothing to do with this
change.

# Documentation

This *is* the documentation change. Verified before writing, in the code
rather than in the prose:

- `sync_module.dart:356` — `Aead1SyncCodec` is what production wires.
- `sync_codec.dart:159` — `PlaintextSyncCodec` survives as the decode
  branch for pre-encryption history; its only other callers are tests.
- `record_ids.dart` — derives from `id_key`, shaped as a v4 UUID.
- `KeyMaterialService` / `KeyMaterial` — one opaque string per account,
  never parsed, at `/account/key-material`.
- `AuthService._unlockOrCreateKeys` — a 404 makes the enrolling device
  adopt with a *fresh* keyring, which is what makes the backup advice
  load-bearing.
- `OpaqueSecrets` and `RegistrationProperties` — the SHA-256 and
  open-by-default claims that survive unchanged.

`doc/encryption.md` was already written against the shipped behaviour and
needed nothing. `doc/architecture.md:148` and `ADR-0005:70` describe
`enc: "none"` correctly as a legacy value nothing writes.

# Follow-up

- `prototype.md` and the READMEs are **D004**; the ADR sweep is **D003**.
  Both were left alone.
- F036 (encryption at rest) and U005 (a dishonest host) remain `backlog`,
  which is why their entries stay in "Still to build".
- B009 (the keyless-adoption race) is `backlog` and documented in
  `doc/encryption.md`. Not repeated here: it is a data-loss race, not a
  confidentiality one, and needs an account nobody has signed into since
  encryption existed.
- Nothing verifies the operator backup advice. If a `doc/operations.md`
  is ever written, `account_key_material` belongs in its restore
  procedure, not only in a threat model.
