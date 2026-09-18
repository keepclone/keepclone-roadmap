# Result

## Commit

The code landed as `03e76b0` and `93f208a` on `agent2`; `bca654b` fixed the
loro undo abort the stable peer made reachable. This is the last commit:

```
doc(sync): say what a device's peer id reveals, and what it does not

A device writes every record of an account under one peer id, so that
id is a durable pseudonym inside every operation it ever makes. The
pages a reader reaches for did not say so: the document page still
described a fresh random peer fixed by a test affordance, and the
residual list did not carry the cost at all.

security.md now states what a holder of the account's keys and the
data reads off the pseudonym, that the missing peer-to-device link is
a cost raised rather than a defence, and that removing a device never
takes its entries back -- there is no sync round and no waiting period
after which they are gone, and no screen may imply one. A trap on the
document page keeps a later tidy-up from re-randomising the peer, from
deriving it, or from dropping the account the stored row names.

Closes B038
```

## Summary

A device writes every record of an account under one peer id. The value is
a random `u64`, minted once per account per device, kept only in that
account's local database, and passed in at construction — so a record's
version vector grows with the devices that touched it rather than with the
times they opened it.

Where to look: the parameter on `MapRecord`/`LoroDocument` and on
`from_checkpoint`/`from_local`, the mint in `keepclone-sync/src/peer.rs`
and its single call in `engine.rs`, and the version-vector proofs in
`keepclone-sync/tests/peer.rs`, which drive the engine rather than the
document primitive.

## Changes

### The parameter

- `core/crates/keepclone-document/src/loro/map_record.rs` — `new(peer)`.
  `impl Default for MapRecord` and `set_peer` are gone; `cut` and
  `rebuild` construct on `self.doc.peer_id()`.
- `core/crates/keepclone-document/src/loro/document.rs` — `new(peer, at)`,
  `blank(peer)`; `set_peer` gone; `reopened_as_self` rebuilds on the
  document's own peer. `opened_over` installs the undo stack after the
  import, on every path that truncates history.
- `core/crates/keepclone-document/src/document.rs` — `peer: u64` is the
  first parameter of `from_checkpoint` and `from_local` on `Document`,
  `SyncSurface` and the blanket impl.
- `core/crates/keepclone-document/src/loro/version.rs` — new.
  `peers_in_version(&[u8])`, so a test outside this crate can count the
  peers a stored record names without naming the CRDT.

### The mint, and the threading

- `core/crates/keepclone-sync/src/peer.rs` — new. `read_or_mint(storage,
  account)` over the `meta` row `"<settings id> <decimal peer>"`, the
  masking that makes `u64::MAX` unrepresentable, and the rule that a row
  minted for another account is replaced rather than adopted.
- `core/crates/keepclone-sync/src/engine.rs` — `peer: u64`, read right
  after `storage.migrate()`; `pub fn peer()` for the facade.
- `core/crates/keepclone-sync/src/{records,apply,seal,compact,fetch,fork,
  rebuild,account_records}.rs` — every record is built on the engine's
  peer; `merge_edit` takes it as a parameter.
- `core/crates/keepclone-core/src/account.rs`, `account/notes.rs`,
  `account/labels.rs` — `self.engine.peer()` at every construction site.
  No facade signature moved: `Account::open` still takes no peer, so no
  shell can supply one.
- `core/playground/src/lib.rs` — `seed()` on an explicit peer, `Pane::new`
  passing its own.

### What the pseudonym reveals

- `doc/security.md` — a "Known residuals" paragraph: what the id is and
  what it is not derived from, that the row names its account, what a
  holder of the account's keys and the data reads off it, elimination and
  pattern as instances of the class this does not address, that removing a
  device does not take its entries back and no screen may imply otherwise,
  and the manual escape.
- `core/doc/architecture/document.md` — the peer id as a constructor
  parameter, and the `trap:` "A peer id is minted once per device and never
  leaves it", which names the four wrong tidy-ups: a random peer per
  document, a derived one, dropping the account tag, and publishing the
  peer-to-device link. The sync-surface table and the undo paragraph now
  describe the peers they actually carry.
- `core/doc/architecture/sync.md` — the `meta` table and its `peer_id` row
  in "The tables".

## Tests

`cd core`: `cargo fmt --check` clean, `cargo clippy --all-targets -- -D
warnings` clean, `cargo test` 487 passed / 0 failed / 20 ignored (464 at
the branch point).

What the new tests prove, all through the real engine:

- a device that opens, writes and closes a record five times leaves one
  version-vector entry, for a map record and for a note;
- two devices, each on its own database, leave two — so the first claim
  cannot be true for the wrong reason;
- a `B037` cut and a note's horizon compaction each carry that one entry
  through unchanged, which is the honest limit as a test;
- the peer is minted once and read back after; a fresh database differs;
- a stored row naming another account, or holding a value this build could
  not have minted, is replaced rather than adopted.

Both mutations were run against them: `read_or_mint` always minting fails
the four session-spanning claims, and ignoring the row's account fails both
account-binding claims.

`crates/keepclone-document/tests/peer_id_range.rs` pins loro 1.16.0's
accepted range, so a crate bump that narrows it fails here.

Checks: `cairn context core/crates/keepclone-document/src/loro/map_record.rs`
lists the new trap, `cairn arch check` 10 findings (unused, the baseline),
`cairn adr check` and `roady task check` no findings. The gate's four greps
read as required.

Not run, and not owed: `fvm flutter analyze`/`test`, `./gradlew test`, the
binding regenerations and the wasm builds. Nothing here can move them.

## Documentation

Updated: `doc/security.md`, `core/doc/architecture/document.md`,
`core/doc/architecture/sync.md`.

Left alone deliberately:

- `frontend/lib/auth/presentation/devices_screen.dart`. The removal dialog
  scopes its claim to the device's own copy — "Notes already on that device
  stay there — removing it here cannot reach it" — and promises nothing
  about the account's records, so it does not imply the sync round or the
  waiting period the limit forbids. No copy change, and no CRDT vocabulary
  in a removal dialog.
- No ADR. The design note settled this as a trade paid by the task; what it
  owed was the `security.md` paragraph and the `trap:`.
- `doc/design-notes/2026-09-17-the-identity-a-change-carries.md` still
  describes `set_peer`. A design note is dated thinking and records what was
  thought then.

## Follow-up

- **Show a removed device's actual id in the devices list**, rather than a
  bare "a device was removed": the id is what carries the information, so
  showing it is what makes the transparency real.
- **Show which records a given peer touched**, so a user could unlink them
  by deleting those notes.
- **Whether a UI may name *which* device won a tie.** It cannot today: a
  device knows its own peer and no other, and naming another would mean
  publishing the peer-to-device link in the devices record, handing the
  attribution back to anyone with the account's keys. A product decision
  weighed on its own.
