# Analysis

B003 (quarantine) and F002 (passphrase) are `done`, so what is true about
encryption has settled and the security doc can be written once.

Verified against the code before planning:

- `SyncModule` wires `Aead1SyncCodec` (`sync_module.dart:356`).
  `PlaintextSyncCodec` appears only in tests and as the decode branch
  `Aead1SyncCodec` keeps for pre-encryption history
  (`sync_codec.dart:159`).
- `record_ids.dart` derives the settings id from the keyring's `id_key`
  and shapes it as a v4 UUID.
- The server stores key material as one opaque string per account,
  never parsed (`KeyMaterialService`, `KeyMaterial.materialJson`), at
  `/account/key-material` (`KeyMaterialController:27`).
- `AuthService._unlockOrCreateKeys` adopts a keyless account by
  generating a keyring and uploading it; nothing re-uploads a keyring an
  account already had.
- `doc/encryption.md` is already written against the shipped behaviour
  and needs no change; it is the detail this doc points at.

The stale claims are confined to four places. Repo-wide grep for
`enc: "none"` and for the hosted-user advice found nothing else wrong:
`doc/architecture.md:148`, `doc/encryption.md` and `ADR-0005:70` all
describe it correctly as a legacy value nothing writes.

Two things changed that the doc never recorded, and accuracy means
adding them rather than only deleting:

- The key material document grows a second wrap when a passphrase is
  set, so its size tells the server which accounts have one. Small, but
  it is a new thing the server learns.
- `account_key_material` is not derivable from anything the user holds.
  A restore that brings back the log without it strands the account, so
  the operator section has to say so.

Out of scope, and left to the tasks that own them: `prototype.md` and
the READMEs (D004), the ADRs (D003), `doc/encryption.md` (already
correct).

# Implementation Strategy

Documentation only; no code changes and no behaviour change. Rewrite
each stale passage against what was verified above, keep every
threat-model claim that survives, and leave the two on-device gaps
(F036, U005) named as plainly as before.

# Files to Modify

- `doc/security.md` — status callout, what the server knows, the
  authentication note on the keychain, "Still to build", "For people
  running this".
- `frontend/doc/architecture.md` — the sync module's envelope paragraph.

# Task Checklist

- [x] Rewrite doc/security.md's encryption sections against what shipped:
      key management is built, records travel as aead-1, record ids derive
      from id_key, PlaintextSyncCodec is test-only.
- [x] Remove the still-to-build entry for key management and the advice to
      tell hosted users you can read their notes.
- [x] Fix frontend/doc/architecture.md's enc:none envelope description.
- [x] Keep every threat-model claim that is still true - the goal is
      accuracy, not optimism - and leave the on-device section saying
      plainly what is still not defended (F036, U005).
- [x] Record what the server newly learns from the key material document,
      and what an operator must back up.

# Risks

- **Optimism.** The temptation is to let "encryption shipped" swallow the
  gaps that remain. Mitigated by keeping the residuals section, the
  on-device section and the integrity entry intact, and by adding the two
  residuals above rather than only deleting text.
- **Drift into neighbouring tasks.** D003 and D004 own the ADRs and the
  status docs; touching them here would duplicate their work.
